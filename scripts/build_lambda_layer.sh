#!/bin/bash
# Build Lambda layer for pydantic-ai dependencies

set -e

echo "🏗️  Building Lambda layer for pydantic-ai..."

# Create layer directory structure
LAYER_DIR="lambda-layer"

# Check if layer already exists
if [ -d "$LAYER_DIR/python" ]; then
    echo "⚠️  Lambda layer already exists at $LAYER_DIR/python"
    read -p "Do you want to rebuild it? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Skipping rebuild"
        exit 0
    fi
fi

# Clean and create layer directory
rm -rf $LAYER_DIR/python
mkdir -p $LAYER_DIR

# Install dependencies for x86_64 architecture using Python 3.11
echo "📦 Installing dependencies using Amazon Linux 2 base image..."
docker run --rm --platform linux/amd64 \
  --entrypoint /bin/bash \
  -v "$PWD/$LAYER_DIR":/var/task \
  public.ecr.aws/lambda/python:3.11 \
  -c "pip install -r /var/task/requirements.txt -t /var/task/python/"

# Create symlink for _griffe compatibility
echo "🔗 Creating _griffe symlink for compatibility..."
cd $LAYER_DIR/python
ln -s griffe/_internal _griffe
cd ../..

echo "✅ Lambda layer built successfully!"
echo "📁 Location: $LAYER_DIR/python/"
echo "📊 Size: $(du -sh $LAYER_DIR/python | cut -f1)"
echo ""
echo "The layer is ready to be used by CDK deployment."
