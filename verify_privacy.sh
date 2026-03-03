#!/bin/bash
# =========================================================================
# SecureRAG — Privacy Verification Script
# Audits all components to confirm telemetry is disabled.
# =========================================================================

echo ""
echo "🔒 SecureRAG — Privacy Audit"
echo "========================================="
echo ""

PASS=0
FAIL=0

check() {
    local label="$1"
    local status="$2"  # 0 = pass, 1 = fail
    if [ "$status" -eq 0 ]; then
        echo "  [✓] $label"
        ((PASS++))
    else
        echo "  [✗] $label"
        ((FAIL++))
    fi
}

# 1. Ollama telemetry
if [ "${OLLAMA_ANALYTICS}" = "false" ] || [ "${OLLAMA_TELEMETRY}" = "false" ]; then
    check "Ollama telemetry: DISABLED" 0
else
    check "Ollama telemetry: NOT SET — run via start_rag.sh" 1
fi

# 2. Streamlit usage stats
STREAMLIT_CONF="$HOME/.streamlit/config.toml"
if [ -f "$STREAMLIT_CONF" ] && grep -q "gatherUsageStats = false" "$STREAMLIT_CONF" 2>/dev/null; then
    check "Streamlit usage stats: DISABLED" 0
else
    check "Streamlit config missing or stats enabled" 1
fi

# 3. ChromaDB telemetry (check source code)
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
if grep -q "anonymized_telemetry=False" "$SCRIPT_DIR/vector_store.py" 2>/dev/null; then
    check "ChromaDB telemetry: DISABLED (in code)" 0
else
    check "ChromaDB telemetry: not confirmed in vector_store.py" 1
fi

# 4. HuggingFace telemetry
if [ "${HF_HUB_DISABLE_TELEMETRY}" = "1" ]; then
    check "HuggingFace telemetry: DISABLED" 0
else
    check "HuggingFace telemetry: NOT SET — run via start_rag.sh" 1
fi

# 5. Streamlit env variable
if [ "${STREAMLIT_BROWSER_GATHER_USAGE_STATS}" = "false" ]; then
    check "Streamlit env telemetry: DISABLED" 0
else
    check "Streamlit env telemetry: NOT SET — run via start_rag.sh" 1
fi

# 6. Check for outbound connections (if running)
if command -v lsof &> /dev/null; then
    OUTBOUND=$(lsof -i -P 2>/dev/null | grep -E "(ollama|python|streamlit)" | grep -v "localhost\|127.0.0.1\|::1\|\*:" | wc -l)
    if [ "$OUTBOUND" -eq 0 ]; then
        check "No outbound connections detected" 0
    else
        check "Outbound connections found — investigate with: lsof -i -P" 1
    fi
else
    echo "  [–] lsof not available — skipping network check"
fi

echo ""
echo "========================================="
echo "  Results: $PASS passed, $FAIL failed"
if [ "$FAIL" -eq 0 ]; then
    echo "  ✅ All checks passed — system is private"
else
    echo "  ⚠️  Some issues found — review above"
fi
echo "========================================="
echo ""
