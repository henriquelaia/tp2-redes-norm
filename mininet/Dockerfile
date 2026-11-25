# Mininet + NORM num só contentor (corre com --privileged).
FROM norm-lab:latest
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      mininet bridge-utils iputils-ping net-tools ethtool \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /lab
