# Laboratório NORM (RFC 5740) — implementação de referência do NRL.
# Etapa 1: compilar o binário `norm` a partir do código-fonte.
FROM debian:bookworm-slim AS build
RUN apt-get update && apt-get install -y --no-install-recommends \
      build-essential git python3 ca-certificates libxml2-dev \
    && rm -rf /var/lib/apt/lists/*
# Commit fixo, para que os três elementos do grupo compilem exactamente o mesmo.
ARG NORM_COMMIT=ddad2f1a420af434ad7232fe4620b0be2137a7c5
RUN git clone --recurse-submodules https://github.com/USNavalResearchLaboratory/norm.git /src/norm \
 && cd /src/norm && git checkout ${NORM_COMMIT} && git submodule update --init --recursive
WORKDIR /src/norm
RUN make -C makefiles -f Makefile.linux -j"$(nproc)" norm

# Etapa 2: imagem de execução, com as ferramentas de rede usadas nos testes.
FROM debian:bookworm-slim
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      iproute2 iptables tcpdump tshark iputils-ping procps coreutils \
      python3 python3-matplotlib \
    && rm -rf /var/lib/apt/lists/*
COPY --from=build /src/norm/bin/norm /usr/local/bin/norm
WORKDIR /lab
CMD ["sleep", "infinity"]
