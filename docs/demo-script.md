# Three-minute product walkthrough

The recording uses the local application with fictional customers and a fresh calendar. The English captions accompany the actions below.

## 0:00–0:20 · Overview

Ten customers have visits booked for tomorrow and four are waiting. Three technicians each have four two-hour windows. Both remaining openings are at 4 PM. A customer asking for 11 AM will need another option.

## 0:20–0:42 · Finding a visit

Open Diagnostics for an overview of the agent workflow. The React dashboard sends requests to FastAPI. LangGraph routes calls, questions and bookings to the appropriate step. Return to Customers and search for Aanya.

## 0:42–1:19 · Confirming a visit

Start a call. Press 7 to hear the choices again, then press 1. Enter “My AC is not cooling. I live near the temple. Tomorrow at 9 AM works for me.”

The agent confirms the visit in English. The simulator shows the conversation and booking status. Open Diagnostics, select the latest turn and expand Structured JSON to see the appliance, fault, landmark and requested time. The execution log explains how the decision was made.

## 1:19–1:50 · Changing the calendar

Select Kabir and press 3. Ask for 11 AM tomorrow. The agent offers 4 PM and holds the current slot. Enter “Fridge not cooling, near Green Park, tomorrow 4 pm”. Check the schedule for the new booking and the waiting customer who received the opening. Cancel Diya’s visit with 2 to see the next eligible customer move off the waiting list.

## 1:50–2:15 · Answering a question

Ask Arjun’s inspection fee question. The policy sets a fee of ₹299. Ask for the total repair cost. A technician needs to inspect the appliance first, so the agent opens a case. Review the conversation and record the next step.

## 2:15–2:40 · Checking the records

The schedule query groups tomorrow’s bookings by technician and start time. A unique constraint prevents two reservations in the same window. The MongoDB document shows the handoff, transcript, retrieved source and route. Its event ID connects it to the PostgreSQL response.

## 2:40–3:00 · Checking the outcomes

Run all eight cases in Test center. Expand the burning-smell example to show the safety response and urgent review. The local logs record the decisions. Hosted LangSmith trace links still require credentials.
