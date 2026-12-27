# Three-minute narration for Mohit Kumar

Speak at a conversational pace. The MP4 has English captions and no recorded voice. The first-person lines below are for Mohit to record.

## 0:00–0:20  •  Introduction

Hi, I’m Mohit Kumar. I built a voice-agent simulation to help an appliance repair team avoid wasted visits. Tomorrow there are ten bookings, three technicians and four people waiting. The dashboard reads actual booking records. Every customer in this example is fictional.

## 0:20–0:42  •  Architecture

A React dashboard sends each customer turn to FastAPI. LangGraph connects the Calling, Detail and Decision agents. Some replies need a policy lookup or a human. I can inspect which route the graph took. Here I’m finding Aanya’s visit and opening the simulator.

## 0:42–1:19  •  Calling and extraction

The customer can press one to confirm, two to cancel or three to move the visit. Seven is invalid, so we save the attempt and repeat the menu. One starts the detail check. Here the customer says in Hindi that the AC isn’t cooling, they live near a temple and want nine tomorrow morning. Pydantic validates the extracted fields. Only then do we confirm the existing slot. The log shows the graph’s decisions.

## 1:19–1:50  •  Scheduling

Kabir wants eleven. The three technicians are already booked, so we hold his existing reservation and offer four in the afternoon. Once he supplies the details, the graph moves him and fills the opening from the waiting list. Here’s a separate cancellation. The first eligible person gets that window. Both changes commit together.

## 1:50–2:15  •  Grounding and review

A customer asks about inspection. The system retrieves the mock fee and shows its source. But the final repair cost depends on diagnosis. There’s no reliable answer, so the agent opens a human case. The coordinator can read the conversation and record what they arranged.

## 2:15–2:40  •  Storage

This PostgreSQL query shows tomorrow’s assignments ordered by technician. The day, technician and window must be unique. MongoDB stores the changing conversation structure. Here’s a real handoff document with the customer’s words, the retrieved source and the route through the graph. The event ID links both stores.

## 2:40–3:00  •  Verification

I’ll run the eight required scenarios in isolation. Each result compares an expected decision with the graph’s actual output. A burning smell gets immediate safety guidance and a human review. The execution logs are available locally. Sharing the two hosted LangSmith traces still requires authentication.
