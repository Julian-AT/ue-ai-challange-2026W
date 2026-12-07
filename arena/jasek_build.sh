#!/bin/sh
# Builds Paul Jasek's agent (2nd at the NeurIPS 2019 Pommerman team radio
# competition; IMPALA with population-based training, TensorFlow 1.14) into
# the local Docker image g187/jasek, a dev-only sparring partner.
set -eu
COMMIT=3bfb69e
# Last playground commit before the agent's final push; master has moved on.
PLAYGROUND=69da607015ef52b9f8e5b09f42a76e050cd22cff
HERE=$(cd "$(dirname "$0")" && pwd)
SRC="$(dirname "$HERE")/build/jasek/PommermanAgent"
CKPT=scalable_population/agents/pbt_long_burnin_no_spread_population_10_ent_0.15_lr_0.001
MEDIA=https://media.githubusercontent.com/media/pauljasek/PommermanAgent/$COMMIT

rm -rf "$SRC" && mkdir -p "$SRC"
curl -sfL "https://codeload.github.com/pauljasek/PommermanAgent/tar.gz/$COMMIT" |
  tar -xz -C "$SRC" --strip-components 1
# The tarball holds Git LFS pointers; fetch the weights themselves.
for f in checkpoint model.ckpt-257597114560.index model.ckpt-257597114560.meta \
  model.ckpt-257597114560.data-00000-of-00002 model.ckpt-257597114560.data-00001-of-00002; do
  curl -sfL -o "$SRC/$CKPT/$f" "$MEDIA/$CKPT/$f"
done
sed -i '' "s|^RUN git clone https://github.com/MultiAgentLearning/playground.git /playground\$|RUN git clone https://github.com/MultiAgentLearning/playground.git /playground \\&\\& git -C /playground checkout $PLAYGROUND|" "$SRC/Dockerfile"
# Unpinned transitive dependencies now resolve to releases that need a newer
# Python or break Flask 0.12; pin them to the versions of the 2018/19 images.
sed -i '' 's|^RUN pip install \.$|RUN pip install pyglet==1.3.2 Werkzeug==0.14.1 Jinja2==2.10 itsdangerous==0.24 MarkupSafe==1.0 \&\& pip install .|' "$SRC/Dockerfile"
docker build -q --platform linux/amd64 -t g187/jasek "$SRC"
echo "built image g187/jasek"
