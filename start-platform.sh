#!/bin/bash
# start-platform.sh — Keeps all port-forwards alive automatically

echo "🚀 Starting AI Platform port-forwards..."

keep_forward() {
  local name=$1
  local svc=$2
  local ns=$3
  local port=$4

  while true; do
    echo "[$name] Starting port-forward on localhost:$port..."
    kubectl port-forward svc/$svc -n $ns $port --address=0.0.0.0 >> /tmp/pf-$name.log 2>&1
    echo "[$name] Port-forward died. Restarting in 3s..."
    sleep 3
  done
}

# ArgoCD UI  →  http://localhost:8888
keep_forward "argocd"    "argocd-server"  "gitops"       "8888:80" &

# Open WebUI →  http://localhost:3000
keep_forward "open-webui" "open-webui"    "ai-platform"  "3000:8080" &

# Grafana    →  http://localhost:3001
keep_forward "grafana"   "grafana"        "observability" "3001:3000" &

# Prometheus →  http://localhost:9091
keep_forward "prometheus" "prometheus"    "observability" "9091:9090" &

# Vault UI   →  http://localhost:8200
keep_forward "vault"     "vault"          "platform"     "8200:8200" &

echo ""
echo "✅ All port-forwards running in background."
echo ""
echo "   🔗 ArgoCD UI   → http://localhost:8888   (admin / xGPh9uJPAVwsiGQX)"
echo "   🔗 Open WebUI  → http://localhost:3000   (AI chat interface)"
echo "   🔗 Grafana     → http://localhost:3001   (monitoring dashboards)"
echo "   🔗 Prometheus  → http://localhost:9091   (metrics)"
echo "   🔗 Vault UI    → http://localhost:8200   (secrets manager)"
echo ""
echo "Press Ctrl+C to stop all port-forwards."

wait
