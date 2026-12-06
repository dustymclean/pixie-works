FROM python:3.12-slim
WORKDIR /app
RUN useradd -m -u 10001 pixie && mkdir -p /app/data && chown pixie:pixie /app/data
COPY --chown=pixie:pixie src ./src
COPY --chown=pixie:pixie web ./web
COPY --chown=pixie:pixie run.py .
USER pixie
EXPOSE 8765
CMD ["python","run.py","--host","0.0.0.0"]
