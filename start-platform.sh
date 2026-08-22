#!/bin/bash
echo "🚀 Starting AI Platform..."

# Copy proxy to /tmp (in case of reboot)
cp ~/Internship/week4/ollama_proxy.py /tmp/ollama_proxy.py

# Start Ollama proxy (strips unsupported 'tools' from requests)
pkill -f "ollama_proxy" 2>/dev/null || true
sleep 1
nohup python3 /tmp/ollama_proxy.py > /tmp/ollama_proxy.log 2>&1 &
echo "✅ Ollama proxy started."

keep_forward() {
  local name=$1; local svc=$2; local ns=$3; local port=$4
  while true; do
    kubectl port-forward svc/$svc -n $ns $port --address=0.0.0.0 >> /tmp/pf-$name.log 2>&1
    sleep 2
  done
}

keep_forward "argocd"     "argocd-server"  "gitops"       "8888:80"   &
keep_forward "open-webui" "open-webui"     "ai-platform"  "3000:8080" &
keep_forward "grafana"    "grafana"        "observability" "3001:3000" &
keep_forward "prometheus" "prometheus"     "observability" "9091:9090" &
keep_forward "vault"      "vault"          "platform"     "8200:8200" &

echo ""
echo "🔗 Open WebUI   → http://localhost:3000  (AI Chat)"
echo "🔗 Grafana      → http://localhost:3001  (admin / admin)"
echo "🔗 Prometheus   → http://localhost:9091  (Metrics)"
echo "🔗 ArgoCD       → http://localhost:8888  (admin / xGPh9uJPAVwsiGQX)"
echo "🔗 Vault        → http://localhost:8200  (Token: root)"
echo ""
echo "Press Ctrl+C to stop all."
wait
