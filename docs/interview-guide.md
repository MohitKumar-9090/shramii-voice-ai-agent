# Explaining repair dispatch in a 20-minute review

Use the English answer first. Then explain the same idea in your own words. Each Hinglish line gives you a starting point. Keep the code open and point to a real decision before moving on.

## Walkthrough

### 0–2 minutes • Start with the problem

“I want to prevent a technician travelling to a locked home. These are ten fictional reservations. Three people can do four visits each. That leaves two free windows, but both are at 4 PM. I can’t promise an 11 AM visit just because the day has spare capacity.”

Point to the three 11 AM cells. Ask yourself why two spare windows cannot satisfy this request.

### 2–4 minutes • Walk through one HTTP request

Open the simulator and start a call. Press 7 then 1. Show the customer message and JSON. Open /api/docs and expand POST /api/calls. Explain the UUID, visit ID, kind and text. One HTTP request represents one turn. The server validates it before deciding anything. The live website uses /api/session, which replays a bounded list in memory. Use the local app for persistence.

### 4–6 minutes • Follow the graph

Open backend/workflow.py at build and follow handle_call in backend/calling.py. Trace validate → calling → detail → decision → persist → complete. Point out that a question takes the retrieval branch. It can reach human without scheduling. A database error aborts the SQL transaction. An invalid booking reference rejects the request. The graph never loops indefinitely.

### 6–8 minutes • Extract facts

Say “एसी ठंडा नहीं कर रहा, मंदिर के पास, कल सुबह 9 बजे”. Show that AC, the reported fault, temple, tomorrow and 9 are present. Notes and urgency stay empty unless supplied. Compare Facts and Details in backend/schemas.py. Follow extract in backend/detail.py. Explain the deterministic path and the optional LangChain model. Neither can manufacture a booking ID or overrule a safety rule.

### 8–10 minutes • Explain retrieval

Ask about the inspection fee. Show KB-01. Ask the unknown repair cost question. Explain why matching the word “cost” is insufficient. The service has a known inspection fee and no general price for repairs. Show the human queue and explain what the coordinator needs to decide.

### 10–13 minutes • Protect the calendar

Use a different customer. Request 11 AM and inspect the alternative. Move to 4 PM with all required facts. Explain the old slot stays reserved while the request is incomplete. The first eligible waiting customer takes the freed slot, still awaiting confirmation. Open backend/dispatch.py and point to free and fill. Mention FIFO, day and slot matching and do-not-call exclusion.

### 13–15 minutes • Prove the database rules

Open the migration, then database/tomorrow.sql. The availability foreign key proves that a specific technician works that window. The unique constraint proves no second booking can own it. The advisory lock protects read-decide-write consistency even when two operators click together. These rules assume non-overlapping two-hour windows. With variable duration, use timestamp ranges and an exclusion constraint.

### 15–17 minutes • Explain failure and recovery

Open docs/mongo-document.json. Match the event ID with the call record. Explain why SQL commits first. MongoDB is updated by an idempotent exporter. If the document write fails, a later retry sends the same ID. A duplicate HTTP request reuses the original response. A changed payload under that ID gets conflict status. Human review pauses calls. Resolving a case never grants permission to call someone who opted out.

### 17–19 minutes • Demonstrate testing

Run the eight scenarios and open the burning-smell result. Show expected versus actual. Open tests/test_databases.py and explain why three competing requests for two openings should produce two moves and one refusal. Show the CI job. Explain the difference between a real LangSmith URL and local graph logs. Never present a local log as a hosted trace.

### 19–20 minutes • Close with trade-offs

“The public demo protects the fixture through a read-only database account. My persistent setup runs PostgreSQL and MongoDB locally. I would add authenticated webhooks, tenant isolation, an independent retry worker, load testing and native-speaker evaluation before production.” Show the integration PDF. Be ready to explain why a simulated call satisfies the exercise.

## 44 questions and answers

### Architecture

1. **What is the main invariant?** A technician may have at most one visit per permitted window.  
   *Ek technician ek time par sirf ek ghar ja sakta hai.*
2. **What is FastAPI?** A Python framework for defining typed HTTP endpoints and generating OpenAPI documentation.  
   *Frontend ka request Python function tak pahunchata hai aur input check karta hai.*
3. **What is React doing?** It renders server data and collects operator actions. Booking decisions stay on the server.  
   *Screen React banata hai. Final booking backend decide karta hai.*
4. **Why TypeScript?** It checks contracts such as Visit and Result while building the interface.  
   *Galat field use karne par build ke time pata chal sakta hai.*
5. **Where do I start reading?** Follow frontend/src/main.tsx to backend/main.py, workflow.py, dispatch.py and store.py.  
   *Click se request, phir decision aur database tak ek example follow karo.*
6. **What is a turn?** One simulated input and its resulting decision, identified by an event UUID.  
   *Ek key ya reply ka ek result aur ek unique ID hota hai.*
7. **Why split the agents?** Contact, extraction and scheduling have different responsibilities and failure modes.  
   *Call ka kaam, baat samajhna aur time book karna alag rakhe hain.*
8. **What is a REST endpoint?** An HTTP method and a path that expose one operation or resource.  
   *GET se list padhte hain. POST se naya action bhejte hain.*

### AI and orchestration

9. **What is LangGraph?** A runtime for stateful graphs of steps with conditional transitions.  
   *Har node ek kaam karta hai aur result ke hisaab se agla node chunta hai.*
10. **What is state?** The shared turn, facts, route, logs and result flowing through nodes. A runtime context holds the board and connection.  
    *State mein conversation ka data hai. Database connection alag rakha hai.*
11. **Why conditional edges?** A cancellation skips detail collection, while a price question needs retrieval.  
    *Har reply ko saare steps se guzarna zaroori nahi hai.*
12. **What is a checkpoint?** A saved graph state at a step boundary. The trace exercise uses memory checkpoints. SQL stores completed turns across restarts.  
    *Beech ka snapshot memory mein hai. Final reply database mein bachta hai.*
13. **What is LangChain?** A toolkit for prompts, models, parsers and composable execution.  
    *Prompt se model aur phir validated output tak ki chain banata hai.*
14. **What is an LLM?** A language model predicts tokens from context. It can help extract text but may be wrong.  
    *Model sentence samajhne mein madad karta hai. Is par booking ka final bharosa nahi karte.*
15. **What is structured output?** Data that follows a known schema, including allowed intents and numeric time fields.  
    *Free text ko fixed fields mein convert karte hain.*
16. **Why Pydantic?** It validates types, bounds and allowed values at runtime.  
    *Agar slot 29 hai ya intent galat hai, validation rok dega.*
17. **How do missing facts work?** Only supplied values are merged. Required fields that remain empty become follow-up prompts.  
    *Landmark nahi bataya to agent poochta hai, khud nahi banata.*
18. **What if the customer changes their mind?** The unavailable intent withdraws confirmation and pauses automation for review.  
    *Pehle haan ke baad ghar par nahi hone ki baat aaye to haan final nahi hai.*
19. **How are languages handled?** The offline parser recognizes common Hindi, English and mixed phrases. The optional model may add quoted fragments.  
    *Common Hindi aur English phrases ke rules hain. Har dialect guaranteed nahi hai.*
20. **Is this speech recognition?** Text drives the workflow. Browser speech input can supply text where supported.  
    *Mic sirf text banata hai. Logic usi text par chalta hai.*
21. **What is LangSmith?** A hosted service for inspecting nested model, retrieval and graph runs.  
    *Kis step par kya hua aur failure kahan aaya, trace mein dekh sakte hain.*
22. **Is an escalation a failed trace?** An expected human handoff is a successful business outcome. The failed trace deliberately uses an unknown visit.  
    *Sahi samay par human ko bhejna success hai. Galat visit ID se actual error dikhate hain.*

### Retrieval

23. **What is RAG?** Retrieval-augmented generation retrieves evidence before producing an answer. This project uses extractive answers.  
    *Pehle guide mein source dhoondte hain, phir usi se jawab dete hain.*
24. **What is an embedding?** A vector representing text. Here each dimension represents a vocabulary term.  
    *Text ko numbers ki list mein badalte hain taaki comparison ho sake.*
25. **What is TF-IDF?** It weights words by document frequency. Here term frequency is binary and rare words receive higher weight.  
    *Jo shabd kam documents mein hai woh match ke liye zyada useful hai.*
26. **Why cosine similarity?** It compares direction. Normalizing every vector makes its dot product the cosine score.  
    *Lambi line ko sirf length ki wajah se advantage nahi milta.*
27. **Why not use an external vector database?** Ten small documents can be searched exactly in process at low cost.  
    *Dus records ke liye alag server ki zaroorat nahi hai.*
28. **What is hallucination?** A plausible unsupported claim. Returning a cleaning price as a repair quote is one example.  
    *Source mein repair price nahi hai to amount bolna galat hoga.*

### Storage and scheduling

29. **Why PostgreSQL?** Relational keys, constraints and transactions protect the calendar.  
    *Related records ko ek saath safe tareeke se update karna hai.*
30. **What is Supabase?** It hosts PostgreSQL. The public demo reads a private schema via a restricted database role.  
    *Managed Postgres hai. Browser ko database password nahi milta.*
31. **What is RLS?** Row-level security applies policies after grants. Only authorized server roles receive access here.  
    *Table permission ke saath row access ka rule bhi lagta hai.*
32. **What is a foreign key?** A reference requiring a matching record. Scheduling a window outside availability fails.  
    *Aisa technician aur time hona chahiye jo availability table mein maujood ho.*
33. **What is a transaction?** A group of operations that commit together or roll back together.  
    *Cancel aur waiting allocation mein aadha kaam save nahi hona chahiye.*
34. **What is a race condition?** Multiple workers can read the same free window before either writes. A lock serializes this demo.  
    *Do requests ek hi seat khaali dekh sakti hain. Lock se ek pehle chalegi.*
35. **Why both a lock and a constraint?** The lock coordinates the workflow. The unique key protects against a different writer.  
    *Ek coordination karta hai aur doosra database ki guarantee deta hai.*
36. **How does FIFO work?** Check the smallest waiting position first and skip incompatible or opted-out customers.  
    *Sabse pehle aaye eligible customer ko chance milta hai.*
37. **Why MongoDB?** Each document can contain nested transcript turns, facts, routes and different source lists.  
    *Conversation ka shape badal sakta hai. Document mein naturally fit hota hai.*
38. **What is the outbox?** A committed response with exported=false represents work still due in MongoDB.  
    *Mongo down ho to SQL record yaad rakhta hai ki kya bhejna baaki hai.*
39. **What is idempotency?** Retrying the same event has the same effect as processing it once.  
    *Network retry se duplicate booking nahi honi chahiye.*
40. **What if the caller opts out?** The preference is persisted separately from the visit and checked before outbound simulation.  
    *Visit ka status badalne se permission wapas nahi aati.*

### Quality and release

41. **How do tests differ?** Unit tests check routing. Integration tests use real databases. Browser checks exercise user actions.  
    *Logic, database aur screen ko alag levels par verify kiya hai.*
42. **What is CI?** GitHub Actions installs dependencies, starts test databases, checks formatting, runs pytest and builds the UI.<br>
    *Push ke baad automated checks chal kar regression pakadte hain.*
43. **Why Docker Compose?** It describes the app and services together so a fresh installation uses consistent versions.  
    *Ek configuration se backend, frontend aur dono databases start ho sakte hain.*
44. **What would change at scale?** Use narrower locks, authenticated tenants, a durable worker, a larger evaluation set and appointment ranges.  
    *Zyada traffic par har request ko ek hi lock par wait nahi karwana chahiye.*

## Practice without memorizing

Draw the path for a wrong key, a full slot and a burning smell from memory. Predict the database rows before each click. Then verify them. If a prediction is wrong, explain the mismatch by pointing to one condition in the source.
