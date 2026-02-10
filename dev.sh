#!/usr/bin/env bash
# ============================================================
# dev.sh — Start, stop, restart, and check the intake system
#
# Usage:
#   ./dev.sh start       Start both frontend and backend
#   ./dev.sh stop        Stop both frontend and backend
#   ./dev.sh restart     Restart both frontend and backend
#   ./dev.sh status      Check if services are running
#   ./dev.sh start:be    Start backend only
#   ./dev.sh start:fe    Start frontend only
#   ./dev.sh stop:be     Stop backend only
#   ./dev.sh stop:fe     Stop frontend only
#   ./dev.sh restart:be  Restart backend only
#   ./dev.sh restart:fe  Restart frontend only
#   ./dev.sh logs:be     Tail backend logs
#   ./dev.sh logs:fe     Tail frontend logs
#
# Log files:
#   Backend:  backend/logs/uvicorn.log
#   Frontend: frontend/vite.log
#
# Ports:
#   Backend:  http://localhost:8000
#   Frontend: http://localhost:5173
# ============================================================

set -euo pipefail

# --- Configuration ---
PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$PROJECT_ROOT/backend"
FRONTEND_DIR="$PROJECT_ROOT/frontend"
BACKEND_PORT=8000
FRONTEND_PORT=5173
BACKEND_VENV="$BACKEND_DIR/.venv"
BACKEND_LOG="$BACKEND_DIR/logs/uvicorn.log"
FRONTEND_LOG="$FRONTEND_DIR/vite.log"

# --- Colors ---
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m' # No Color

# ============================================================
# Helper functions
# ============================================================

print_header() {
    echo ""
    echo -e "${CYAN}${BOLD}========================================${NC}"
    echo -e "${CYAN}${BOLD}  Agentic Intake System — Dev Manager${NC}"
    echo -e "${CYAN}${BOLD}========================================${NC}"
    echo ""
}

info()    { echo -e "${CYAN}[INFO]${NC}  $1"; }
success() { echo -e "${GREEN}[OK]${NC}    $1"; }
warn()    { echo -e "${YELLOW}[WARN]${NC}  $1"; }
error()   { echo -e "${RED}[ERROR]${NC} $1"; }

# Returns 0 (true) if a process is listening on the given port.
is_port_in_use() {
    local port=$1
    lsof -iTCP:"$port" -sTCP:LISTEN -t >/dev/null 2>&1
}

# Returns the PID(s) listening on the given port, or empty string.
get_pids_on_port() {
    local port=$1
    lsof -iTCP:"$port" -sTCP:LISTEN -t 2>/dev/null || true
}

# Kills all processes on a given port. Waits briefly for clean exit.
kill_on_port() {
    local port=$1
    local pids
    pids=$(get_pids_on_port "$port")

    if [ -z "$pids" ]; then
        return 0
    fi

    # Try graceful shutdown first (SIGTERM)
    for pid in $pids; do
        kill "$pid" 2>/dev/null || true
    done

    # Wait up to 5 seconds for processes to exit
    local waited=0
    while [ $waited -lt 5 ]; do
        if ! is_port_in_use "$port"; then
            return 0
        fi
        sleep 1
        waited=$((waited + 1))
    done

    # Force kill if still running
    pids=$(get_pids_on_port "$port")
    if [ -n "$pids" ]; then
        for pid in $pids; do
            kill -9 "$pid" 2>/dev/null || true
        done
        sleep 1
    fi
}

# ============================================================
# Status
# ============================================================

status_backend() {
    if is_port_in_use "$BACKEND_PORT"; then
        local pids
        pids=$(get_pids_on_port "$BACKEND_PORT")
        success "Backend  is ${GREEN}running${NC} on port $BACKEND_PORT (PID: $pids)"
        return 0
    else
        warn "Backend  is ${YELLOW}stopped${NC} (port $BACKEND_PORT free)"
        return 1
    fi
}

status_frontend() {
    if is_port_in_use "$FRONTEND_PORT"; then
        local pids
        pids=$(get_pids_on_port "$FRONTEND_PORT")
        success "Frontend is ${GREEN}running${NC} on port $FRONTEND_PORT (PID: $pids)"
        return 0
    else
        warn "Frontend is ${YELLOW}stopped${NC} (port $FRONTEND_PORT free)"
        return 1
    fi
}

show_status() {
    info "Checking service status..."
    echo ""
    status_backend  || true
    status_frontend || true
    echo ""
}

# ============================================================
# Start
# ============================================================

start_backend() {
    if is_port_in_use "$BACKEND_PORT"; then
        warn "Backend is already running on port $BACKEND_PORT"
        return 0
    fi

    info "Starting backend (FastAPI + uvicorn) on port $BACKEND_PORT..."

    # Verify venv exists
    if [ ! -d "$BACKEND_VENV" ]; then
        error "Python venv not found at $BACKEND_VENV"
        error "Run: cd $BACKEND_DIR && python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
        return 1
    fi

    # Ensure logs directory exists
    mkdir -p "$BACKEND_DIR/logs"

    # Activate venv and start uvicorn in background
    (
        cd "$BACKEND_DIR"
        source "$BACKEND_VENV/bin/activate"
        nohup uvicorn app.main:app --reload --port "$BACKEND_PORT" \
            > "$BACKEND_LOG" 2>&1 &
    )

    # Wait for the server to come up (max 15 seconds)
    local waited=0
    while [ $waited -lt 15 ]; do
        if is_port_in_use "$BACKEND_PORT"; then
            success "Backend started on http://localhost:$BACKEND_PORT"
            return 0
        fi
        sleep 1
        waited=$((waited + 1))
    done

    error "Backend failed to start within 15 seconds. Check logs:"
    error "  tail -f $BACKEND_LOG"
    return 1
}

start_frontend() {
    if is_port_in_use "$FRONTEND_PORT"; then
        warn "Frontend is already running on port $FRONTEND_PORT"
        return 0
    fi

    info "Starting frontend (Vite dev server) on port $FRONTEND_PORT..."

    # Verify node_modules exist
    if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
        error "node_modules not found. Run: cd $FRONTEND_DIR && npm install"
        return 1
    fi

    # Start vite in background
    (
        cd "$FRONTEND_DIR"
        nohup npx vite --port "$FRONTEND_PORT" \
            > "$FRONTEND_LOG" 2>&1 &
    )

    # Wait for the server to come up (max 15 seconds)
    local waited=0
    while [ $waited -lt 15 ]; do
        if is_port_in_use "$FRONTEND_PORT"; then
            success "Frontend started on http://localhost:$FRONTEND_PORT"
            return 0
        fi
        sleep 1
        waited=$((waited + 1))
    done

    error "Frontend failed to start within 15 seconds. Check logs:"
    error "  tail -f $FRONTEND_LOG"
    return 1
}

start_all() {
    info "Starting all services..."
    echo ""
    start_backend
    start_frontend
    echo ""
    info "Both services started. Open ${BOLD}http://localhost:$FRONTEND_PORT${NC} in your browser."
}

# ============================================================
# Stop
# ============================================================

stop_backend() {
    if ! is_port_in_use "$BACKEND_PORT"; then
        warn "Backend is not running (port $BACKEND_PORT already free)"
        return 0
    fi

    info "Stopping backend on port $BACKEND_PORT..."
    kill_on_port "$BACKEND_PORT"

    if ! is_port_in_use "$BACKEND_PORT"; then
        success "Backend stopped"
    else
        error "Failed to stop backend on port $BACKEND_PORT"
        return 1
    fi
}

stop_frontend() {
    if ! is_port_in_use "$FRONTEND_PORT"; then
        warn "Frontend is not running (port $FRONTEND_PORT already free)"
        return 0
    fi

    info "Stopping frontend on port $FRONTEND_PORT..."
    kill_on_port "$FRONTEND_PORT"

    if ! is_port_in_use "$FRONTEND_PORT"; then
        success "Frontend stopped"
    else
        error "Failed to stop frontend on port $FRONTEND_PORT"
        return 1
    fi
}

stop_all() {
    info "Stopping all services..."
    echo ""
    stop_backend
    stop_frontend
    echo ""
    success "All services stopped."
}

# ============================================================
# Restart
# ============================================================

restart_backend() {
    info "Restarting backend..."
    echo ""
    stop_backend
    sleep 1
    start_backend
}

restart_frontend() {
    info "Restarting frontend..."
    echo ""
    stop_frontend
    sleep 1
    start_frontend
}

restart_all() {
    info "Restarting all services..."
    echo ""
    stop_backend
    stop_frontend
    sleep 1
    start_backend
    start_frontend
    echo ""
    info "Both services restarted. Open ${BOLD}http://localhost:$FRONTEND_PORT${NC} in your browser."
}

# ============================================================
# Logs
# ============================================================

logs_backend() {
    if [ ! -f "$BACKEND_LOG" ]; then
        error "No backend log file found at $BACKEND_LOG"
        return 1
    fi
    info "Tailing backend logs (Ctrl+C to stop)..."
    tail -f "$BACKEND_LOG"
}

logs_frontend() {
    if [ ! -f "$FRONTEND_LOG" ]; then
        error "No frontend log file found at $FRONTEND_LOG"
        return 1
    fi
    info "Tailing frontend logs (Ctrl+C to stop)..."
    tail -f "$FRONTEND_LOG"
}

# ============================================================
# Usage
# ============================================================

usage() {
    echo -e "${BOLD}Usage:${NC} ./dev.sh <command>"
    echo ""
    echo -e "${BOLD}Commands:${NC}"
    echo "  start        Start both frontend and backend"
    echo "  stop         Stop both frontend and backend"
    echo "  restart      Restart both frontend and backend"
    echo "  status       Check if services are running"
    echo ""
    echo "  start:be     Start backend only"
    echo "  start:fe     Start frontend only"
    echo "  stop:be      Stop backend only"
    echo "  stop:fe      Stop frontend only"
    echo "  restart:be   Restart backend only"
    echo "  restart:fe   Restart frontend only"
    echo ""
    echo "  logs:be      Tail backend logs"
    echo "  logs:fe      Tail frontend logs"
    echo ""
    echo -e "${BOLD}Ports:${NC}"
    echo "  Backend:  http://localhost:$BACKEND_PORT"
    echo "  Frontend: http://localhost:$FRONTEND_PORT"
}

# ============================================================
# Main
# ============================================================

main() {
    local command="${1:-}"

    if [ -z "$command" ]; then
        print_header
        usage
        echo ""
        show_status
        exit 0
    fi

    print_header

    case "$command" in
        start)       start_all ;;
        stop)        stop_all ;;
        restart)     restart_all ;;
        status)      show_status ;;
        start:be)    start_backend ;;
        start:fe)    start_frontend ;;
        stop:be)     stop_backend ;;
        stop:fe)     stop_frontend ;;
        restart:be)  restart_backend ;;
        restart:fe)  restart_frontend ;;
        logs:be)     logs_backend ;;
        logs:fe)     logs_frontend ;;
        help|-h|--help)
            usage
            ;;
        *)
            error "Unknown command: $command"
            echo ""
            usage
            exit 1
            ;;
    esac
}

main "$@"
