# CHRIST FreeTime Planner

Smart Dashboard Application - Python Programming (MCA411-2), Component 3
CHRIST (Deemed to be University), Central Campus

**Name:** Alby Jose
**Class:** 2 MCA A
**Register No:** 2647107

## About
A smart dashboard that helps CHRIST students make use of their free time between classes.
It reads the student's timetable, finds free slots, checks live weather, and recommends
indoor or outdoor campus activities that fit each slot.

## Features
- **Dashboard** - live status (in class / free now), today's schedule, weather and quick stats
- **Student Profile** - department, year, interests and indoor/outdoor preference
- **My Timetable** - add classes manually, upload a CSV, or load a sample timetable
- **Free-Time Finder** - free slots for each day and free hours per day chart
- **Campus Activities** - indoor and outdoor facilities with opening hours and open/closed status
- **Recommendations** - activities scored by interests, weather, duration and facility timings
- **AI Coach** - Gemini-powered study and free-time plans and chat (needs a Gemini API key)
- **Daily Planner** - schedule activities into free slots without clashing with classes
- **Analytics & Report** - weekly report of planned activities, plus a sample survey data tab

## Tech Stack
Python, Streamlit, Pandas, NumPy, Plotly, SQLite, Requests, Google Gemini API

## Real-Time Data
- Live weather for the campus location from Open-Meteo (https://open-meteo.com), no API key needed
- Live date, time and class/free status based on Asia/Kolkata time

## Files
- `app.py` - the whole application (UI, SQLite database, logic, charts)
- `requirements.txt` - libraries needed
- `.gitignore` - files excluded from Git

## Run Locally (Windows PowerShell)
    python -m pip install -r requirements.txt
    python -m streamlit run app.py

## Deploy
Push to GitHub, open share.streamlit.io, select the repository, set main file to `app.py`.
Optional secret for the AI Coach: `GEMINI_API_KEY`.

## Notes
- The survey data in Analytics is **simulated sample data** (randomly generated) used only to demonstrate the charts. It is not real survey data.
- Facility timings are assumed and should be verified with the university.
- Data is stored in SQLite, which may reset when the free Streamlit app restarts.

## Live App
https://christ-freetime-planner.streamlit.app/
