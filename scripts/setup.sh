#!/bin/bash
# Setup script for Phase 0

set -e

echo "🚀 Setting up Advanced Pydantic AI Pattern - Phase 0"

# Check Python version
echo "📋 Checking Python version..."
python3 --version

# Create virtual environment
echo "🔧 Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "✅ Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "⬆️  Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "📦 Installing dependencies..."
pip install -r requirements.txt

# Install dev dependencies
echo "📦 Installing dev dependencies..."
pip install -r requirements-dev.txt

# Copy .env.example to .env if not exists
if [ ! -f .env ]; then
    echo "📝 Creating .env file from .env.example..."
    cp .env.example .env
    echo "⚠️  Please update .env with your AWS account details"
fi

# Bootstrap CDK (if not already done)
echo "🏗️  Checking CDK bootstrap..."
echo "Run: cdk bootstrap aws://ACCOUNT-ID/REGION"

echo ""
echo "✅ Phase 0 setup complete!"
echo ""
echo "Next steps:"
echo "1. Update .env file with your AWS account details"
echo "2. Run: source venv/bin/activate"
echo "3. Run: cdk bootstrap (if not already done)"
echo "4. Run: cdk synth"
echo "5. Run: cdk deploy"
echo "6. Run: pytest tests/unit/"
