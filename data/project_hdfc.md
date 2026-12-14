# Project: HDFC Bank FAQ Assistant (fine-tuned LLM + RAG)

## Summary
A governed assistant that answers HDFC Bank customer questions only from 1,405 official HDFC FAQs, cites its sources, and refuses or escalates when unsure. Two-person team; Pranati led the fine-tuning pipeline. Stack: Python, PyTorch, Hugging Face Transformers, PEFT (LoRA), TRL, bitsandbytes (QLoRA), MLflow, FastAPI, sentence-transformers, promptfoo, pytest, GitHub Actions. Code: github.com/pranatipradhanwork-alt/Hdfc-bank-custom-llm-pipeline-project

## Fine-tuning with LoRA and QLoRA
Base model Llama 3.2 1B. LoRA trains small adapter matrices instead of all weights, so it fits on a laptop GPU; QLoRA additionally loads the base model in 4-bit. QLoRA 4-bit on NVIDIA, LoRA on Apple Silicon, one training script for any hardware. Every run logged in MLflow. The live model trained in 8 minutes on an RTX 4050. One epoch beat three (ROUGE-L 0.91 vs 0.86) because validation loss stopped improving after about 0.7 epochs: more epochs overfitted.

## RAG-aware training (the key idea)
Fine-tuning teaches behaviour (tone, answer only from the FAQs); retrieval supplies the facts. The model was trained on the exact prompt it sees when serving: system prompt plus the top-3 retrieved FAQs. This raised ROUGE-L on customer-worded questions from 0.51 to 0.91 (a 78% gain), versus 0.74 without RAG-aware training.

## Retrieval
Embeddings with BAAI/bge-small-en-v1.5 (384 dimensions), normalised, cosine similarity, top-3 FAQs. No vector database: 1,405 x 384 is one matrix product, exact and takes milliseconds; at hundreds of thousands of documents switch to FAISS or pgvector. Below 0.70 similarity the assistant escalates instead of guessing.

## Guardrails and safety
Input and output guardrails: PII masking (including card numbers typed with spaces), prompt-injection detection, blocking transactions, questions about other banks, and unsupported figures. Released only after 36/36 promptfoo red-team attacks and 86/86 live requests passed. 65 pytest tests in CI.

## Evaluation and human review
Compared base vs fine-tuned, with and without retrieval, on held-out and reworded questions. A blind two-grader human review of 50 answers exposed a rewording failure that ROUGE missed; the fix lifted fully correct answers from 62% to 82% (31/50 to 41/50) and cut harmful answers by 40% (5 to 3). Lesson: word-overlap metrics are not enough, humans must read real answers.

## Deployment
FastAPI service with login, roles and rate limits; model registry with approved, rejected and rollback versions. Live demo runs from a Mac through a fixed ngrok link.
