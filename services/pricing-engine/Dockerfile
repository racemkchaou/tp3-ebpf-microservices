FROM golang:1.22-alpine AS build
WORKDIR /src
COPY go.mod main.go ./
# Pas de "-ldflags -s -w" : Beyla a besoin de la table des symboles Go pour poser ses uprobes
RUN CGO_ENABLED=0 go build -o /pricing-engine .

FROM alpine:3.20
COPY --from=build /pricing-engine /pricing-engine
EXPOSE 8080
ENTRYPOINT ["/pricing-engine"]