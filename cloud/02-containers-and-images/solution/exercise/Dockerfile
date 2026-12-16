FROM python:3.13-slim@sha256:0000000000000000000000000000000000000000000000000000000000000000 AS build
WORKDIR /src
COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --prefix=/install -r requirements.txt
COPY app/ app/

FROM python:3.13-slim@sha256:0000000000000000000000000000000000000000000000000000000000000000
LABEL org.opencontainers.image.source="https://example.com/acme/orders"
RUN apt-get update \
 && apt-get install -y --no-install-recommends tini \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid app --no-create-home app
COPY --from=build /install /usr/local
COPY --from=build /src/app /app
WORKDIR /app
EXPOSE 8080
USER 10001:10001
ENTRYPOINT ["tini", "--"]
CMD ["python", "-m", "app"]
