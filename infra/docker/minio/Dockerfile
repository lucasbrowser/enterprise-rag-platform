FROM golang:1.24.13-alpine3.23 AS build

ARG MINIO_VERSION=RELEASE.2025-09-07T16-13-09Z
ARG MC_VERSION=RELEASE.2025-08-13T08-35-41Z

RUN CGO_ENABLED=0 go install -trimpath -ldflags="-s -w" "github.com/minio/minio@${MINIO_VERSION}" \
    && CGO_ENABLED=0 go install -trimpath -ldflags="-s -w" "github.com/minio/mc@${MC_VERSION}"

FROM alpine:3.22.2

RUN apk add --no-cache ca-certificates curl \
    && addgroup -S -g 10001 minio \
    && adduser -S -D -H -u 10001 -G minio minio \
    && mkdir -p /data /home/minio/.mc \
    && chown -R 10001:10001 /data /home/minio

COPY --from=build /go/bin/minio /usr/local/bin/minio
COPY --from=build /go/bin/mc /usr/local/bin/mc

USER 10001:10001
WORKDIR /home/minio
VOLUME ["/data"]
EXPOSE 9000 9001
ENTRYPOINT ["minio"]
CMD ["server", "/data", "--console-address", ":9001"]
