# HR and behavioural notes

DRAFT: Pranati, rewrite these in your own words. The app only repeats what is written here.

## Strengths (why should we hire you)
Attention to detail (grading paddy lots against exact standards; catching that ROUGE missed a rewording failure in the HDFC project). Adaptability (moved from chemistry and quality inspection into AI/ML). Never giving up. Time management. Patience with people (settling grading disputes with farmers calmly).

## Weaknesses (and what I do about them)
I get nervous at the start under pressure: I prepare short notes and practise out loud, and the nerves pass once I start. I hesitate to ask for help: I now set a time limit, and if I am stuck after it, I ask. I find it hard to say no: I check my current tasks and deadlines before agreeing to new work.

## Teamwork story
In the two-person HDFC project I owned the fine-tuning pipeline. RAG-aware training meant my training prompt had to match the serving prompt exactly, so the two halves of the system had to stay in sync. Result: customer-worded accuracy (ROUGE-L) went from 0.51 to 0.91.

## Failure or challenge story (a time you failed, a mistake, a bug)
In Voyage Analytics an instructor typed "abc" into my gender classifier and it confidently said "male". I treated it as a real bug: added input checks, an "uncertain" answer for unknown names, and retrained on 31,297 world names. Never-seen-name accuracy rose from 76.4% to 88.6%. Lesson: a model must know when it does not know.

## Why GenAI engineering
I like building things people can actually use, and GenAI lets one person ship a useful assistant end to end. I have done it hands-on: fine-tuning, RAG, guardrails, evaluation and deployment in the HDFC project.

## Career goal
Short term: join a team as a GenAI / AI-ML engineer and ship reliable LLM features. Long term: lead the design of safe, well-evaluated AI systems.
