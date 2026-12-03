FROM python:3.13.5-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /opt/mission
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && pip check && groupadd -g 10001 mission && useradd -u 10001 -g 10001 -M mission && mkdir /state && chown 10001:10001 /state
COPY app app
COPY data data
# Verify graph API import at build time; real graph execution is checked by verify.sh.
RUN python -c "from langgraph.graph import StateGraph, START, END; import pypdf"
USER 10001:10001
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000","--no-access-log"]
