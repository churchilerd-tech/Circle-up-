import asyncio
import getpass
import json
import websockets


async def receive_messages(websocket):
    try:
        async for response in websocket:
            data = json.loads(response)
            print("\nReceived:")
            print(json.dumps(data, indent=2))
    except websockets.ConnectionClosed:
        print("\nConnection closed.")


async def main():
    token = getpass.getpass("Enter JWT token (hidden): ").strip()
    conversation_id = int(input("Conversation ID: "))

    uri = f"ws://127.0.0.1:8006/ws/{conversation_id}"

    try:
        async with websockets.connect(uri) as websocket:
            await websocket.send(json.dumps({
                "type": "auth",
                "token": token
            }))

            response = json.loads(await websocket.recv())
            print("\nConnection:", response)

            if response.get("type") != "connected":
                return

            receiver = asyncio.create_task(
                receive_messages(websocket)
            )

            try:
                while True:
                    command = await asyncio.to_thread(
                        input,
                        "\nMessage (/delivered ID, /read ID, /quit): "
                    )

                    if command.strip() == "/quit":
                        break

                    parts = command.strip().split(maxsplit=1)

                    if len(parts) == 2 and parts[0] in (
                        "/delivered", "/read"
                    ):
                        event = {
                            "type": parts[0][1:],
                            "message_id": int(parts[1])
                        }
                    else:
                        event = {
                            "type": "message",
                            "content": command
                        }

                    await websocket.send(json.dumps(event))

            finally:
                receiver.cancel()
                await asyncio.gather(
                    receiver,
                    return_exceptions=True
                )

    except Exception as exc:
        print("Error:", exc)


if __name__ == "__main__":
    asyncio.run(main())
