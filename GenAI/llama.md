1. Run lama server
llama-server.exe
2. installing new model in llama
llama-server -hf ggml-org/Qwen3-8B-GGUF:Q4_K_M   
3. llama-server -m ggml-org/Qwen3-8B-GGUF:Q4_K_M  --host 0.0.0.0 --port 8080 --jinja