#!/usr/bin/env bash
# ============================================================
# setup.sh — Install all dependencies for a new environment
#
# Sets up both backend (Python) and frontend (Node.js) from
# scratch. Run once after cloning the repository.
#
# Usage:
#   chmod +x setup.sh
#   ./setup.sh
#
# What it does:
#   1. Checks prerequisites (Python 3.12+, Node.js 18+, npm)
#   2. Creates Python virtual environment
#   3. Installs backend Python dependencies
#   4. Installs frontend npm dependencies
#   5. Creates .env from .env.example (if not present)
#   6. Runs backend and frontend tests to verify setup
#
# After setup, start the app with:
#   ./dev.sh start
# ============================================================

set -euo pipefail

# --- Configuration ---
PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$PROJECT_ROOT/backend"
FRONTEND_DIR="$PROJECT_ROOT/frontend"
BACKEND_VENV="$BACKEND_DIR/.venv"
MIN_PYTHON_MAJOR=3
MIN_PYTHON_MINOR=12
MIN_NODE_MAJOR=18

# --- Colors ---
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m'

# ============================================================
# Helper functions
# ============================================================

info()    { echo -e "${CYAN}[INFO]${NC}  $1"; }
success() { echo -e "${GREEN}[OK]${NC}    $1"; }
warn()    { echo -e "${YELLOW}[WARN]${NC}  $1"; }
fail()    { echo -e "${RED}[FAIL]${NC} $1"; exit 1; }

print_header() {
    echo ""
    echo -e "${CYAN}${BOLD}================================================${NC}"
    echo -e "${CYAN}${BOLD}  CT Intake Platform — Environment Setup${NC}"
    echo -e "${CYAN}${BOLD}================================================${NC}"
    echo ""
}

print_summary() {
    echo ""
    echo -e "${GREEN}${BOLD}================================================${NC}"
    echo -e "${GREEN}${BOLD}  Setup Complete${NC}"
    echo -e "${GREEN}${BOLD}================================================${NC}"
    echo ""
    echo -e "  ${BOLD}Start the application:${NC}"
    echo "    ./dev.sh start"
    echo ""
    echo -e "  ${BOLD}Or start individually:${NC}"
    echo "    ./dev.sh start:be    # Backend  → http://localhost:8000"
    echo "    ./dev.sh start:fe    # Frontend → http://localhost:5173"
    echo ""
    echo -e "  ${BOLD}Run tests:${NC}"
    echo "    cd backend  && ./.venv/bin/python -m pytest tests/ -q"
    echo "    cd frontend && npx vitest run"
    echo ""
    if [ ! -f "$BACKEND_DIR/.env" ] || grep -q "your-gemini-api-key-here" "$BACKEND_DIR/.env" 2>/dev/null; then
        echo -e "  ${YELLOW}${BOLD}Action required:${NC}"
        echo "    Edit ${BOLD}backend/.env${NC} and add your GOOGLE_API_KEY"
        echo "    Get one at: https://aistudio.google.com/apikey"
        echo ""
    fi
}

# ============================================================
# Step 1: Check prerequisites
# ============================================================

check_prerequisites() {
    info "Checking prerequisites..."
    echo ""

    # --- Python ---
    if ! command -v python3 &>/dev/null; then
        fail "Python 3 is not installed. Install Python ${MIN_PYTHON_MAJOR}.${MIN_PYTHON_MINOR}+ from https://python.org"
    fi

    PYTHON_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
    PYTHON_MAJOR=$(python3 -c "import sys; print(sys.version_info.major)")
    PYTHON_MINOR=$(python3 -c "import sys; print(sys.version_info.minor)")

    if [ "$PYTHON_MAJOR" -lt "$MIN_PYTHON_MAJOR" ] || { [ "$PYTHON_MAJOR" -eq "$MIN_PYTHON_MAJOR" ] && [ "$PYTHON_MINOR" -lt "$MIN_PYTHON_MINOR" ]; }; then
        fail "Python ${MIN_PYTHON_MAJOR}.${MIN_PYTHON_MINOR}+ is required (found ${PYTHON_VERSION})"
    fi
    success "Python $PYTHON_VERSION"

    # --- Node.js ---
    if ! command -v node &>/dev/null; then
        fail "Node.js is not installed. Install Node.js ${MIN_NODE_MAJOR}+ from https://nodejs.org"
    fi

    NODE_VERSION=$(node -v | sed 's/v//')
    NODE_MAJOR=$(echo "$NODE_VERSION" | cut -d. -f1)

    if [ "$NODE_MAJOR" -lt "$MIN_NODE_MAJOR" ]; then
        fail "Node.js ${MIN_NODE_MAJOR}+ is required (found ${NODE_VERSION})"
    fi
    success "Node.js $NODE_VERSION"

    # --- npm ---
    if ! command -v npm &>/dev/null; then
        fail "npm is not installed. It should come with Node.js."
    fi

    NPM_VERSION=$(npm -v)
    success "npm $NPM_VERSION"

    echo ""
}

# ============================================================
# Step 2: Backend setup
# ============================================================

setup_backend() {
    info "Setting up backend..."
    echo ""

    # --- Create virtual environment ---
    if [ -d "$BACKEND_VENV" ]; then
        success "Python venv already exists at backend/.venv"
    else
        info "Creating Python virtual environment..."
        python3 -m venv "$BACKEND_VENV"
        success "Created venv at backend/.venv"
    fi

    # --- Upgrade pip ---
    info "Upgrading pip..."
    "$BACKEND_VENV/bin/python" -m pip install --upgrade pip --quiet
    success "pip upgraded"

    # --- Install dependencies ---
    info "Installing Python dependencies (this may take a minute)..."
    "$BACKEND_VENV/bin/pip" install -r "$BACKEND_DIR/requirements.txt" --quiet
    success "Python dependencies installed"

    # --- Create .env if missing ---
    if [ -f "$BACKEND_DIR/.env" ]; then
        success ".env file already exists"
    elif [ -f "$BACKEND_DIR/.env.example" ]; then
        cp "$BACKEND_DIR/.env.example" "$BACKEND_DIR/.env"
        warn "Created backend/.env from .env.example — edit it to add your API keys"
    else
        warn "No .env.example found — you will need to create backend/.env manually"
    fi

    # --- Create logs directory ---
    mkdir -p "$BACKEND_DIR/logs"

    echo ""
}

# ============================================================
# Step 3: Frontend setup
# ============================================================

setup_frontend() {
    info "Setting up frontend..."
    echo ""

    # --- Install npm dependencies ---
    if [ -d "$FRONTEND_DIR/node_modules" ]; then
        info "node_modules exists — running npm install to sync..."
    else
        info "Installing npm dependencies (this may take a minute)..."
    fi

    (cd "$FRONTEND_DIR" && npm install --silent 2>&1 | tail -3)
    success "npm dependencies installed"

    echo ""
}

# ============================================================
# Step 4: Verify setup with tests
# ============================================================

verify_setup() {
    info "Verifying setup by running tests..."
    echo ""

    # --- Backend tests ---
    info "Running backend tests..."
    BACKEND_RESULT=$("$BACKEND_VENV/bin/python" -m pytest "$BACKEND_DIR/tests/" -q --tb=no 2>&1 | tail -1)
    if echo "$BACKEND_RESULT" | grep -q "passed"; then
        success "Backend tests: $BACKEND_RESULT"
    else
        warn "Backend tests: $BACKEND_RESULT"
    fi

    # --- Frontend tests ---
    info "Running frontend tests..."
    FRONTEND_RESULT=$(cd "$FRONTEND_DIR" && npx vitest run --reporter=verbose 2>&1 | grep "Tests" | head -1)
    if echo "$FRONTEND_RESULT" | grep -q "passed"; then
        success "Frontend tests: $FRONTEND_RESULT"
    else
        warn "Frontend tests: $FRONTEND_RESULT"
    fi

    echo ""
}

# ============================================================
# Main
# ============================================================

main() {
    print_header
    check_prerequisites
    setup_backend
    setup_frontend
    verify_setup
    print_summary
}

main
