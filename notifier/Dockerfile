FROM golang:1.27-alpine@sha256:70bd7ddea8b6cbe5d6943cde279d6b67feb10cc924fb9100d1d8757c1575b280 AS build
WORKDIR /src
COPY go.mod go.sum* ./
RUN go mod download
COPY . .
# go mod download выполнен выше (слои go.mod/go.sum кэшируются);
# tidy здесь не нужен — go.sum коммичен, зависимости не мутируют при сборке.
RUN CGO_ENABLED=0 go build -o /notifier .

FROM alpine:3.24@sha256:f59abe656b692d901e184be3445e084786602108599d2a51d229c0f5a48c71bf
COPY --from=build /notifier /notifier
CMD ["/notifier"]