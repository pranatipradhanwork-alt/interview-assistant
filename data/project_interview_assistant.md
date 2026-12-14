# Project: Interview Assistant (this app)

## Summary
A web app that works on phone and laptop: speak or type an interview question, get a short streamed answer personalised from my resume and project notes using RAG. FastAPI backend, React (Vite) frontend, free Groq LLM (OpenAI gpt-oss-120b), local embeddings (bge-small via fastembed) and a FAISS index. Runs on an 8 GB M2 Mac with one command.

## How it works
The question is classified (DSA, SQL, GenAI, HR) with keyword rules, the top 3 matching note sections are retrieved from FAISS, a prompt is built with a style for that question type, and Groq streams the answer back token by token so the first words show in under a second.

## Version 2 features
Voice input: the browser's built-in speech recognition shows words live, and 1.8 seconds of silence counts as the end of the question; browsers without it (Firefox) record audio and send it to Groq's free Whisper model. Upload your own PDF, Markdown or text files and they are chunked (900 characters, 150 overlap) and added to the FAISS index. Follow-up memory sends the last 3 questions and answers. Every interview question goes to gpt-oss-120b; a test showed the smaller 20B model inventing numbers in an HR answer. Phone access goes through a free Cloudflare tunnel (phones need https for the microphone), locked with a PIN checked in constant time.
