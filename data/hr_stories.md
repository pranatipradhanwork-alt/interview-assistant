# HR and behavioural notes

My own answers, in my own words. The app only uses what is written here.

## Tell me about yourself (introduce yourself)
I'm Pranati. You have my resume, so let me tell you what it doesn't show. I have always been more curious about what happens behind the screen than how it looks. When I started using AI every day, I kept wondering how it comes up with its answers. That curiosity is why I started my MS in AI and ML after my MCA, alongside my job. Then I learned that AI can have the right answer in front of it and still get it wrong. In our HDFC chatbot, the FAQ said 21 was the minimum age for a car loan for self-employed people, and our model wrote 20. A score didn't show me that; I found it when I read the answers one by one. Since then, I don't trust a score until I have read the answers myself. And Strip Reader didn't start as a portfolio project: people often ask me to read their prescriptions, so I built an app that reads a photo of a medicine strip and explains it in three languages. So that's me: I get curious, I build, and I check my own work. I'm looking for a GenAI or AI/ML role where I can do that for real users.

## Why do you want to leave your current job
I have worked as a Quality Assistant since December 2022, but my education is in computers. I completed my MCA in 2022, and since August 2025 I have been studying for an MS in AI and ML while working. In that time I built LLM, RAG and machine learning projects; for example, I built Strip Reader alone and launched it online. This is the work I want to do full time, and my current role doesn't offer it.

## Career gap (why did you start AI only in 2025, after MCA in 2022)
After my MCA, my family situation needed me to take a stable job, so I joined a government job. But my interest in tech never went away. In August 2025 I started my MS in AI and ML through AlmaBetter while working, and I have built my projects alongside my job.

## Strengths (what are your strengths)
Three things set me apart. First, I don't trust a good-looking score until I've checked it. In our two-person HDFC Bank assistant project the ROUGE score looked fine, but when we reviewed 50 answers by hand we found the model failing on reworded customer questions. I wrote the training code for the fix, and fully correct answers rose from 62% to 82%. Second, when something goes wrong I fix the root cause. In my travel project the flight price model scored a perfect R-squared of 1.000. Instead of celebrating, I found it was only looking up the route and class, so I added a fallback model for unseen routes that scores 0.88. Third, I finish before deadlines: I delivered 3 end-to-end projects and submitted my capstone on time. So you would get someone who ships, and checks that what she ships actually works.

## Why should we hire you (why you, what can you bring to us)
You need someone who can build GenAI features that are reliable, not just demos. In a two-person team I led the fine-tuning pipeline for a banking FAQ assistant: LoRA fine-tuning of Llama 3.2 1B, with RAG and guardrails, released only after it passed 36 out of 36 red-team attacks. I also check the work: our human review of 50 answers caught a failure the metric missed, I wrote the training code for the fix, and correct answers rose from 62% to 82%. I have also built Strip Reader on my own, and it is live online. So I can start contributing quickly with Python, RAG and testing.

## Weakness (what is your biggest weakness, and what I do about it)
My weakness is that I get nervous in the first few minutes when I present my work. Before my capstone viva on my HDFC Bank project, I was worried I would freeze while explaining the technical parts. So I prepared short notes for each part of the project, practised explaining it out loud, and recorded the project video, which made me rehearse the full story. In the viva the nerves passed within the first minute, once I started explaining something I had built myself. I still prepare this way before every presentation.

## Teamwork story (tell me about a time you worked in a team, a disagreement or conflict with a teammate)
Disagreement with a teammate: in our two-person HDFC project, the Llama training used bitsandbytes for 4-bit QLoRA, which is made mainly for NVIDIA GPUs, and it crashed on my Mac. So I suggested also training a smaller model, Qwen, on the Mac with normal LoRA, so the project could run on both Windows and Mac. My teammate felt that using two models would downgrade the project, and had a point: when I first tested Qwen it scored 0.35 on reworded questions, while our main Llama model scored 0.51. So Llama stayed the main model. But I kept using Qwen to test ideas. I tried training it with the same FAQ context it sees when answering, and its score rose to 0.74. We then used that method on Llama; my teammate ran the final training, and Llama went from 0.51 to 0.91 (ROUGE-L). I learned that a disagreement is best settled with a test: my teammate was right about which model to use, and my experiment helped make it better.

## Failure or challenge story (a time you failed, a mistake, a bug)
In Voyage Analytics an instructor typed "abc" into my gender classifier and it confidently said "male". I treated it as a real bug: added input checks, an "uncertain" answer for unknown names, and retrained on 31,297 world names. Never-seen-name accuracy rose from 76.4% to 88.6%. Lesson: a model must know when it does not know.

## Why GenAI / why AI-ML, why not another role
My base is my MCA. After that, because of my family situation, I joined a government job, but I was always drawn to tech, and I always wanted to learn how things work in the backend, not the frontend. Today AI is everywhere and I ask it questions every day, so I became curious: how does AI come up with its answer, and how does it work behind the scenes? I also kept getting ideas. In my grading job, I thought an AI app could make the work easier. People often ask me to read their prescriptions, so I built Strip Reader, which reads a photo of a medicine strip and explains it in three languages. So I joined AlmaBetter to learn it properly, and that made me even more excited about AI.

## Career goal (where do you see yourself in five years, future plans)
Short term: join a team as a GenAI / AI-ML engineer and ship reliable LLM features. Long term: lead the design of safe, well-evaluated AI systems.

## Why are you better than AI (what can you do that AI cannot)
I don't compete with AI, I use it every day. AI is faster than me at writing code and text. What I add is judgment and responsibility. For example, our HDFC chatbot scored well on the original questions. When we reviewed 50 answers by hand, we found it failed when customers reworded their questions. I wrote the training code for the fix, my teammate ran the final training, and correct answers went from 62% to 82%. AI can give a confident answer that is wrong. My job is to decide what to test, find where it fails, and take responsibility for what reaches the customer.

## Did AI write your projects (did you use AI tools)
I used AI tools for help. I can explain the design, the results and what failed. For example, I can explain why our HDFC chatbot did well on the original questions but failed on reworded ones. Please ask me about any part.

## Is AlmaBetter AI/ML Trainee a job (training, not work experience)
No, it isn't a job. I'm a learner in AlmaBetter's program, which is connected to my MS from Woolf University. That is why I put it under Training Experience and not under Work Experience. It is project-based learning, so I build projects as I study. For example, in DeepCSAT I used 85,907 customer support records to build a TensorFlow neural network that predicts which customers are unhappy. It reached an AUC of 0.82.

## How does an LLM come up with its answer
An LLM is a model trained on a huge amount of text to predict the next token. A token is a word or a part of a word. When I ask a question, it is first split into tokens, and each token becomes numbers called embeddings. Then transformer layers use attention to see which words matter to each other. The model then gives a probability to every possible next token, picks one, adds it to the text, and repeats until the answer is complete. So it predicts a likely answer. It doesn't check the facts by itself, so it can sound confident and still be wrong. In our HDFC chatbot we used RAG, so the model first gets the relevant FAQs. But for one car loan question, the FAQ said self-employed people must be at least 21, and the model wrote 20. It had the right FAQ and still produced the wrong number. We caught it only because we checked the answers by hand.
