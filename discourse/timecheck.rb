puts "now: #{Time.zone.now}"

puts "--- Bob's posts (ids 41..44) ---"
Post.with_deleted.where(id: 41..44).each do |p|
  puts "post #{p.id}: updated_at=#{p.updated_at} deleted_at=#{p.deleted_at} (age #{((Time.zone.now - p.updated_at) / 1.day).round(1)} days)"
end
u = Upload.find_by(id: 12)
puts "upload 12: created_at=#{u&.created_at} (age #{u ? ((Time.zone.now - u.created_at) / 1.day).round(1) : 'n/a'} days)"

sys = Discourse.system_user
first = PostCreator.create!(sys, title: "timecheck throwaway topic #{SecureRandom.hex(3)}",
                            raw: "throwaway control topic for the retention job check", skip_validations: true)
old_post = PostCreator.create!(sys, topic_id: first.topic_id, raw: "throwaway reply that we back-date by sixty days", skip_validations: true)
new_post = PostCreator.create!(sys, topic_id: first.topic_id, raw: "throwaway reply that we leave unshifted today", skip_validations: true)

Post.where(id: [old_post.id, new_post.id]).update_all(user_deleted: true, deleted_at: nil)
Post.where(id: old_post.id).update_all(updated_at: 60.days.ago)
Post.where(id: new_post.id).update_all(updated_at: Time.zone.now)

show = lambda do |label|
  puts "--- #{label} ---"
  [[:old_post, old_post], [:new_post, new_post]].each do |name, post|
    r = Post.with_deleted.find_by(id: post.id)
    puts "#{name} (id #{post.id}): exists=#{!r.nil?} deleted_at=#{r&.deleted_at.inspect} user_deleted=#{r&.user_deleted.inspect} updated_at=#{r&.updated_at}"
  end
end
show.call("BEFORE running the job")
Jobs::DestroyOldDeletionStubs.new.execute({})
show.call("AFTER running the job")
puts "topic id for cleanup: #{first.topic_id}"
