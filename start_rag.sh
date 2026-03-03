#!/bin/bash
# =========================================================================
# SecureRAG — One-Command Launch Script
# Starts Ollama + Streamlit with all telemetry disabled.
# =========================================================================

set -e

# --- Privacy: export telemetry-disabling variables -----------------------
export OLLAMA_ANALYTICS=false
export OLLAMA_TELEMETRY=false
export ANONYMIZED_TELEMETRY=false
export HF_HUB_DISABLE_TELEMETRY=1
export STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
export STREAMLIT_TELEMETRY=false

# Uncomment the next two lines for full air-gapped mode (after initial setup):
# export TRANSFORMERS_OFFLINE=1
# export HF_HUB_OFFLINE=1

echo "🔒 SecureRAG — Starting in privacy mode"
echo "   All telemetry: DISABLED"
echo ""

# --- Ensure Streamlit config exists --------------------------------------
STREAMLIT_DIR="$HOME/.streamlit"
STREAMLIT_CONF="$STREAMLIT_DIR/config.toml"
if [ ! -f "$STREAMLIT_CONF" ]; then
    mkdir -p "$STREAMLIT_DIR"
    cat > "$STREAMLIT_CONF" <<EOF
[browser]
gatherUsageStats = false

[server]
address = "localhost"
EOF
    echo "   Created Streamlit config at $STREAMLIT_CONF"
fi

# --- Start Ollama (if not already running) --------------------------------
if ! pgrep -x "ollama" > /dev/null 2>&1; then
    echo "   Starting Ollama..."
    ollama serve > /dev/null 2>&1 &
    sleep 2
else
    echo "   Ollama already running ✓"
fi

# --- Activate conda environment ------------------------------------------
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

if command -v conda &> /dev/null; then
    echo "   Activating conda environment (myrag)..."
    eval "$(conda shell.bash hook)"
    conda activate myrag 2>/dev/null || echo "   ⚠️  'myrag' env not found — using current Python"
fi

# --- Launch Streamlit ----------------------------------------------------
echo ""
echo "🚀 Launching SecureRAG at http://localhost:8501"
echo "   Press Ctrl+C to stop."
echo ""

cd "$SCRIPT_DIR"
streamlit run streamlit_rag_interface.py --server.address localhost
