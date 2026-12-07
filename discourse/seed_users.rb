require "json"
require "securerandom"
require "base64"
require "tempfile"

RateLimiter.disable

require "zlib"
def tiny_png(r, g, b)
  chunk = lambda do |type, data|
    [data.bytesize].pack("N") + type.b + data + [Zlib.crc32(type.b + data)].pack("N")
  end
  sig = [137, 80, 78, 71, 13, 10, 26, 10].pack("C*")
  ihdr = [1, 1, 8, 2, 0, 0, 0].pack("NNCCCCC")
  idat = Zlib::Deflate.deflate([0, r, g, b].pack("C*"))
  sig + chunk.call("IHDR", ihdr) + chunk.call("IDAT", idat) + chunk.call("IEND", "".b)
end

Group.refresh_automatic_groups!

# Change this one function to match Khushi's token format later.
def tok(name, kind)
  "dc#{name}#{kind}#{SecureRandom.hex(3)}"
end

def make_user(name)
  user = User.find_by_username(name)
  unless user
    user = User.new(username: name, email: "#{name}@example.com",
                    password: SecureRandom.hex(12), name: name.capitalize)
    user.active = true
    user.approved = true
    user.save!
    user.activate
  end
  user.change_trust_level!(TrustLevel[1]) if user.trust_level < 1
  user
end

def post!(label, user, opts)
  creator = PostCreator.new(user, opts.merge(skip_validations: true))
  post = creator.create
  if post.nil? || !post.persisted? || creator.errors.present?
    puts "ERROR #{label} for #{user.username}: #{creator.errors.full_messages.inspect}"
    if opts[:topic_id]
      t = Topic.find_by(id: opts[:topic_id])
      g = Guardian.new(user)
      puts "  DIAG tl=#{user.trust_level} topic=#{t.inspect[0, 80]} can_see=#{t && g.can_see?(t)} can_create=#{t && g.can_create?(Post, t)} closed=#{t&.closed} category=#{t&.category_id.inspect}"
    end
    return nil
  end
  puts "ok #{label} for #{user.username} (post #{post.id}, topic #{post.topic_id})"
  post
end

tokens = {}

%w[carol alice bob].each do |name|
  user = make_user(name)
  t = %w[post reply profile pm upload].to_h { |k| [k.to_sym, tok(name, k)] }
  tokens[name] = t.transform_keys(&:to_s)

  user.user_profile.update!(bio_raw: "About me: #{t[:profile]} is my bio marker.")

  first = post!("topic", user, category: (Category.find_by(id: SiteSetting.uncategorized_category_id)&.id || Category.order(:id).first.id), title: "Canary topic from #{name} #{SecureRandom.hex(4)}",
    raw: "This post contains #{t[:post]} so we can trace it later.")
  tid = first&.topic_id

  if tid
    post!("reply", user, topic_id: tid,
      raw: "A reply from #{name} containing #{t[:reply]} for tracing.")
  end

  post!("pm", user, title: "Private note from #{name} #{SecureRandom.hex(4)}",
    raw: "Private message from #{name} with #{t[:pm]} inside it.",
    archetype: Archetype.private_message,
    target_usernames: (name == "carol" ? "user1" : "carol"))

  begin
    png = tiny_png(rand(256), rand(256), rand(256))
    f = Tempfile.new([t[:upload], ".png"]); f.binmode; f.write(png); f.rewind
    up = UploadCreator.new(f, "#{t[:upload]}.png").create_for(user.id)
    post!("upload", user, topic_id: tid, raw: "Image from #{name}: #{up.short_url}") if tid
  rescue => e
    puts "WARN upload failed for #{name}: #{e.class} #{e.message}"
  end
  puts "seeded #{name}"
end

File.write(Rails.root.join("tmp", "tokens.json"), JSON.pretty_generate(tokens))
puts "wrote tmp/tokens.json"
