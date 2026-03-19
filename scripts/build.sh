#!/bin/bash

# Build script for Docker images
# Usage: ./scripts/build.sh [development|production] [tag]

set -e

# Default values
TARGET=${1:-production}
TAG=${2:-latest}
IMAGE_NAME="backend-image"

echo "Building $IMAGE_NAME:$TAG for $TARGET environment..."

# Build the Docker image
docker build \
    --target $TARGET \
    -t $IMAGE_NAME:$TAG \
    -f Dockerfile \
    .

echo "Successfully built $IMAGE_NAME:$TAG for $TARGET environment"
