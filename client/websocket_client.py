#!/usr/bin/env python3
"""
WebSocket client for testing streaming responses
"""
import asyncio
import json
import sys
import argparse
import os
import websockets
from typing import Optional
from urllib.parse import quote


async def test_streaming(websocket_url: str, message: str, token: Optional[str] = None):
    """
    Test streaming WebSocket connection
    
    Args:
        websocket_url: WebSocket URL
        message: Message to send
        token: Optional Cognito JWT token for authentication
    """
    # Add token to URL as query parameter if provided
    if token:
        separator = "&" if "?" in websocket_url else "?"
        websocket_url = f"{websocket_url}{separator}token={token}"
        print(f"🔐 Using authentication token")
    
    print(f"Connecting to {websocket_url.split('?')[0]}...")
    
    try:
        async with websockets.connect(websocket_url) as websocket:
            print("✅ Connected!")
            
            # Send message
            payload = json.dumps({"message": message})
            await websocket.send(payload)
            print(f"\n📤 Sent: {message}\n")
            print("📥 Streaming response:")
            print("-" * 50)
            
            # Receive streaming response
            full_response = ""
            while True:
                try:
                    response = await websocket.recv()
                    data = json.loads(response)
                    
                    if "error" in data:
                        print(f"\n❌ Error: {data['error']}")
                        break
                    
                    if data.get("done"):
                        print("\n" + "-" * 50)
                        print("✅ Streaming complete!")
                        break
                    
                    token = data.get("token", "")
                    if token:
                        print(token, end="", flush=True)
                        full_response += token
                        
                except websockets.exceptions.ConnectionClosed:
                    print("\n⚠️  Connection closed")
                    break
                except Exception as e:
                    print(f"\n❌ Error receiving: {str(e)}")
                    break
            
            print(f"\n\n📊 Total characters received: {len(full_response)}")
            
    except websockets.exceptions.InvalidStatusCode as e:
        if e.status_code == 401:
            print(f"❌ Authentication failed: Unauthorized (401)")
            print("💡 Tip: Use --token option with a valid Cognito JWT token")
            print("   Get token using: scripts/get_token.sh")
        else:
            print(f"❌ Connection error: {e.status_code}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Connection error: {str(e)}")
        sys.exit(1)


def main():
    """Main function"""
    parser = argparse.ArgumentParser(description="WebSocket streaming client")
    parser.add_argument("--url", required=True, help="WebSocket URL")
    parser.add_argument(
        "--message",
        default="Tell me a short story about AWS serverless",
        help="Message to send"
    )
    parser.add_argument(
        "--token",
        help="Cognito JWT token for authentication (optional, can also use TOKEN env var)"
    )
    
    args = parser.parse_args()
    
    # Get token from args or environment variable
    token = args.token or os.environ.get("TOKEN")
    
    # Run async test
    asyncio.run(test_streaming(args.url, args.message, token))


if __name__ == "__main__":
    main()
