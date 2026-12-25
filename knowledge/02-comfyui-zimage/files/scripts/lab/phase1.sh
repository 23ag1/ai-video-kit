#!/bin/bash
# Этап 1: какая база лучше. 1200x1600, промпт v6, лора 0.9, два сида.
cd "$(dirname "$0")/.."
P="--prompt-file prompts/girl_clean.txt --stage1-only"
run() { local tag=$1; shift
  for s in 101 404; do
    echo "== $tag s$s"; .venv/bin/python run_clown.py $P --seed $s --tag lab1/${tag}_s$s "$@" | tail -1
  done; }
run A_euler_simple      --ksampler --sampler euler --scheduler simple --steps1 9
run B_clown_2m_eta05    --sampler multistep/dpmpp_2m --scheduler ddim_uniform --steps1 10 --eta 0.5
run C_clown_2m_eta0     --sampler multistep/dpmpp_2m --scheduler ddim_uniform --steps1 10 --eta 0
run D_dpmppsde_ddim     --ksampler --sampler dpmpp_sde --scheduler ddim_uniform --steps1 9
run E_clown_res2s_bong  --sampler exponential/res_2s --scheduler bong_tangent --steps1 8 --eta 0.5
run F_euler_sgm_lora085 --ksampler --sampler euler --scheduler sgm_uniform --steps1 9 --lora 0.85
.venv/bin/python lab/sheet.py lab1
echo ЭТАП1_ГОТОВ
