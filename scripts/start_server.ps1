# Start llama.cpp for run.py.
#   .\scripts\start_server.ps1 -Model path\to\qwen2.5-3b-instruct-q4_k_m.gguf
param(
    [Parameter(Mandatory = $true)][string]$Model,
    [string]$Server = 'llama-server',
    [int]$Port = 8081,
    [int]$Threads = 4
)

# One slot (-np 1), so each step reuses the prompt cache of the one before it.
& $Server -m $Model -c 4096 -np 1 -t $Threads --host 127.0.0.1 --port $Port --seed 7
