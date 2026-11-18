# LESSON 17 - Shortcut commands
# Purpose: make db / make seed / make test / make run instead of typing long commands.
# Every rule is written as "name: ; command". That form needs no TAB characters, so copy-paste can't break it.
# Run `make` on its own to see the list.

PY = .venv/bin/python

.PHONY: help install db seed ingest run frontend test eval up seed-docker logs down

help:        ; @grep -E '^[a-z-]+: +;.*#= ' Makefile | grep -v '^help' | sed -E 's/^([a-z-]+):.*#= (.*)/  make \1 -> \2/'

install:     ; $(PY) -m pip install -r requirements.txt     #= install the Python libraries
db:          ; docker compose up -d postgres                 #= start only the database
seed:        ; $(PY) -m scripts.seed                         #= reset the database to fresh synthetic data
ingest:      ; $(PY) -m app.rag.ingest                       #= (re)build the document search index
run:         ; $(PY) -m uvicorn app.api.main:app --reload --port 8000   #= start the backend on your Mac
frontend:    ; cd frontend && npm run dev                    #= start the React UI (http://localhost:5173)
test:        ; $(PY) -m pytest -q                            #= run all tests
eval:        ; $(PY) -m scripts.run_eval                     #= measure retrieval + refusal quality
up:          ; docker compose up -d --build                  #= build and start database + backend in Docker
seed-docker: ; docker compose exec api python -m scripts.seed   #= reset data using the Docker backend
logs:        ; docker compose logs -f api                    #= follow the Docker backend's logs
down:        ; docker compose down                           #= stop the Docker containers (data is kept)