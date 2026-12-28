# Shramii Voice AI Agent

[Download the narrated walkthrough](https://github.com/MohitKumar-9090/shramii-voice-ai-agent/releases/download/v1.2.0/Shramii-Demo-Final.mp4) · [English subtitles](demo.srt)

This three-minute demonstration uses fictional customers and a local calendar. The simulator places no real calls. The synthetic English narration uses Kokoro’s Michael voice.

## 0:00 · Visit planning

Hi, I’m Mohit Kumar. I built Shramii, a voice AI agent that helps repair teams confirm visits. Tomorrow, three technicians have ten appointments between them. Four customers are waiting, and the only openings are at 4 PM. What happens if someone wants to change their time?

## 0:20 · LangGraph and LangChain

LangGraph routes each reply through the workflow you see here. An optional LangChain model helps extract details from the conversation.

## 0:29 · Customer lookup

I’ll start with Aanya’s appointment in the customer list. These are fictional customers, so I can simulate a call without dialing anyone.

## 0:38 · Voice and text

I can type, use the microphone, or play back the agent’s response. The Calling Agent offers three choices. Confirm, cancel, or reschedule. Watch what happens when I press seven. It repeats the choices. I’ll press one to confirm. Now the Detail Agent asks about the repair. Aanya says her AC isn’t cooling. She lives near the temple. She confirms tomorrow at 9 AM, and the booking turns green.

## 1:06 · Structured details

In Diagnostics, I can follow that decision step by step. Here’s the structured JSON behind the confirmation. It captures the appliance, fault, landmark, date and time.

## 1:19 · Rescheduling and cancellations

Now Kabir presses three to move his visit. He wants 11 AM, but every technician is booked. The Decision Agent offers 4 PM and holds his original slot until he accepts. That frees up 9 AM for Rohan, the first eligible customer on the waiting list. Next, I’ll press two to cancel Diya’s visit. Raj gets that opening. Now eleven of the twelve windows are booked.

## 1:50 · Retrieval and human review

Arjun asks about the inspection fee. With RAG, the agent retrieves the inspection policy. The fee is ₹299. The total repair cost depends on an inspection, so the agent escalates the question. A coordinator can read the entire exchange here. I’ll resolve the case with a note that Arjun will get a quote after inspection.

## 2:15 · Technician schedule

Here’s the schedule in PostgreSQL, sorted by technician and start time. A unique constraint prevents two customers from booking the same technician at the same time.

## 2:28 · Conversation records

MongoDB stores the conversation and the reason for the handoff. On the right, you can see the policy the agent used. A shared event ID links the records across both databases.

## 2:41 · Eight required scenarios

Finally, I’ll run all eight required scenarios on separate test data. Each row compares the expected decision with the actual result. Here, a burning smell triggers safety guidance and an urgent referral to a person. All eight scenarios passed. Thanks for watching.
