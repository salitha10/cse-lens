# The worker runs the same Python package as the API. Build with the API directory as context:
#   docker build -f apps/worker/Dockerfile apps/api
# The ingest queue must run with concurrency 1 so cse.lk sees one request at a time.
ARG API_IMAGE=cse-lens-api
FROM ${API_IMAGE}
CMD ["celery", "-A", "cse_lens.worker.celery_app", "worker", "-Q", "ingest,default", "--concurrency", "1", "--loglevel", "INFO"]
