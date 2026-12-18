old = 60.days.ago
Post.with_deleted.where(id: 41..44).update_all(updated_at: old, deleted_at: old)
Upload.where(id: 12).update_all(created_at: old, updated_at: old)
puts "back-dated"

Jobs::DestroyOldDeletionStubs.new.execute({})
Jobs::DestroyOldHiddenPosts.new.execute({})
Jobs::CleanUpUploads.new.execute({})
Jobs::PurgeDeletedUploads.new.execute({})

puts "posts still in DB: #{Post.with_deleted.where(id: 41..44).count}"
puts "bob upload still in DB: #{Upload.where(id: 12).count}"
