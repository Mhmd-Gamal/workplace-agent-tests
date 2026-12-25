# Start a local llama.cpp server with one slot, so consecutive requests that share the system prompt
# and documents reuse the prompt cache.
#   .\scripts\start_server.ps1 -Model path\to\qwen2.5-1.5b-instruct-q4_k_m.gguf
param(
    [Parameter(Mandatory = $true)][string]$Model,
    [string]$Server = 'llama-server',
    [int]$Port = 8081,
    [int]$Threads = 4
)
& $Server -m $Model -c 4096 -np 1 -t $Threads --host 127.0.0.1 --port $Port --seed 7
