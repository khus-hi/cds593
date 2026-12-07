# Run inside the Discourse app:  bin/rails runner delete_user.rb <username> <admin_username> <mode>
# mode: delete_posts | keep_posts | anonymize
# Uses Discourse's OWN deletion code (UserDestroyer / UserAnonymizer), not raw SQL.
username, admin_name, mode = ARGV
mode ||= "delete_posts"

user = User.find_by_username(username)
abort("ERROR: no such user #{username}") unless user
admin = User.find_by_username(admin_name) || User.where(admin: true).first
abort("ERROR: no admin user found") unless admin

begin
  if mode == "anonymize"
    UserAnonymizer.new(user, admin).make_anonymous
    puts "OK anonymized #{username}"
  else
    opts = { context: "deletion audit" }
    opts[:delete_posts] = true if mode == "delete_posts"
    res = UserDestroyer.new(admin).destroy(user, opts)
    puts "OK destroy returned #{res.inspect} (mode=#{mode})"
  end
rescue => e
  puts "ERROR #{e.class}: #{e.message}"
  exit 1
end
