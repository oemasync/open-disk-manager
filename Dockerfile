# Open Partition Manager — build image
#
# Build:
#   docker build -t opm .
# Run (device access required for real partition work):
#   docker run --rm -it --privileged -v /dev:/dev opm opm list
#
# The image builds the CLI + core library. The GUI needs Qt and is intended
# for desktop use, so it is not included here.

FROM debian:bookworm-slim AS builder

RUN apt-get update && apt-get install -y --no-install-recommends \
    cmake g++ libblkid-dev ninja-build \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /src
COPY . .
RUN cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTS=OFF -G Ninja \
    && cmake --build build -j"$(nproc)"

FROM debian:bookworm-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    libblkid1 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /src/build/src/cli/opm /usr/local/bin/opm
COPY --from=builder /src/man/opm.1 /usr/local/share/man/man1/opm.1

# External tools used for optional features (honest errors when absent).
RUN apt-get update && apt-get install -y --no-install-recommends \
    chntpw cryptsetup dislocker efibootmgr openssl testdisk \
    && rm -rf /var/lib/apt/lists/*

# Run as an unprivileged user. Real partition work still needs device
# access passed in at run time (e.g. --device=/dev/sda, or --privileged
# together with the host device group); the image itself no longer runs
# arbitrary processes as root.
RUN groupadd --system opm && useradd --system --gid opm --home-dir /nonexistent --no-create-home opm
USER opm

ENTRYPOINT ["opm"]
