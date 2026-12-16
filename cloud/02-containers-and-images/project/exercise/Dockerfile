# TODO(7): rewrite this file so that dflint reports no findings. Keep both stages, tini, and EXPOSE 8080.
FROM python:latest AS build
WORKDIR /src
ADD requirements.txt .
RUN pip install --prefix=/install -r requirements.txt
ADD app/ app/

FROM python:latest
ENV SERVICE_TOKEN=abc123
RUN apt-get update
RUN apt-get install -y --no-install-recommends tini
RUN curl -fsSL https://example.com/tool.sh | bash
COPY --from=build /install /usr/local
COPY --from=build /src/app /app
WORKDIR /app
EXPOSE 8080
CMD python -m app
