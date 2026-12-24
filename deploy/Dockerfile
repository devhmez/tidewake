# A Tidewake server. Build it from the project folder:
#   docker build -f deploy/Dockerfile -t tidewake-server .
FROM debian:bookworm-slim AS engine
ARG GODOT=4.7.2-stable
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl unzip
WORKDIR /get
RUN base="https://github.com/godotengine/godot/releases/download/${GODOT}" \
 && zip="Godot_v${GODOT}_linux.x86_64.zip" \
 && curl -fsSLO "$base/$zip" && curl -fsSLO "$base/SHA512-SUMS.txt" \
 && grep " $zip\$" SHA512-SUMS.txt | sha512sum -c - \
 && unzip -q "$zip" && mv "Godot_v${GODOT}_linux.x86_64" /godot && chmod +x /godot

FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends libfontconfig1 && rm -rf /var/lib/apt/lists/* \
 && useradd --create-home keeper
COPY --from=engine /godot /usr/local/bin/godot
COPY deploy/project.godot /srv/tidewake/project.godot
COPY game /srv/tidewake/game
COPY net /srv/tidewake/net
RUN chown -R keeper /srv/tidewake
USER keeper
WORKDIR /srv/tidewake
EXPOSE 8787
CMD ["godot", "--headless", "--path", ".", "--script", "net/serve.gd", "--", "8787"]
