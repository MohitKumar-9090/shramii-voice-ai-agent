db = db.getSiblingDB('shramii')
db.workflows.find({handoff: true}, {visit_id:1, reason:1, transcript:1, created_at:1}).sort({created_at:-1})
