import asyncio
import getpass
import json
import websockets


async def main():
    token = getpass.getpass("Enter User 3 JWT token (hidden): ").strip()

    if not token:
        print("JWT token is required.")
        return

    uri = "ws://127.0.0.1:8006/ws/1"

    try:
        async with websockets.connect(uri) as websocket:
            await websocket.send(json.dumps({
                "type": "auth",
                "token": token
            }))

            response = await asyncio.wait_for(
                websocket.recv(),
                timeout=10
            )

            print("Server response:")
            print(json.dumps(json.loads(response), indent=2))

    except websockets.exceptions.ConnectionClosed as exc:
        print(f"Connection closed: code={exc.code}, reason={exc.reason}")

    except TimeoutError:
        print("Connection timed out.")

    except OSError as exc:
        print(f"Connection error: {exc}")


asyncio.run(main())
