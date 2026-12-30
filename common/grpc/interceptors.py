from collections.abc import Callable, Iterator

import grpc

RequestHook = Callable[[str, grpc.ServicerContext], None]


class RequestInterceptor(grpc.ServerInterceptor):
    """Run an application hook for every RPC, independently of TLS verification."""

    def __init__(self, request_hook: RequestHook) -> None:
        self._request_hook = request_hook

    def intercept_service(
        self,
        continuation: Callable[
            [grpc.HandlerCallDetails], grpc.RpcMethodHandler | None
        ],
        handler_call_details: grpc.HandlerCallDetails,
    ) -> grpc.RpcMethodHandler | None:
        handler = continuation(handler_call_details)
        if handler is None:
            return None

        method = handler_call_details.method

        if handler.unary_unary:
            def unary_unary(request: object, context: grpc.ServicerContext) -> object:
                self._request_hook(method, context)
                return handler.unary_unary(request, context)

            return grpc.unary_unary_rpc_method_handler(
                unary_unary,
                request_deserializer=handler.request_deserializer,
                response_serializer=handler.response_serializer,
            )

        if handler.unary_stream:
            def unary_stream(
                request: object, context: grpc.ServicerContext
            ) -> Iterator[object]:
                self._request_hook(method, context)
                yield from handler.unary_stream(request, context)

            return grpc.unary_stream_rpc_method_handler(
                unary_stream,
                request_deserializer=handler.request_deserializer,
                response_serializer=handler.response_serializer,
            )

        if handler.stream_unary:
            def stream_unary(
                request_iterator: Iterator[object], context: grpc.ServicerContext
            ) -> object:
                self._request_hook(method, context)
                return handler.stream_unary(request_iterator, context)

            return grpc.stream_unary_rpc_method_handler(
                stream_unary,
                request_deserializer=handler.request_deserializer,
                response_serializer=handler.response_serializer,
            )

        if handler.stream_stream:
            def stream_stream(
                request_iterator: Iterator[object], context: grpc.ServicerContext
            ) -> Iterator[object]:
                self._request_hook(method, context)
                yield from handler.stream_stream(request_iterator, context)

            return grpc.stream_stream_rpc_method_handler(
                stream_stream,
                request_deserializer=handler.request_deserializer,
                response_serializer=handler.response_serializer,
            )

        raise NotImplementedError("Unsupported gRPC RPC handler type")
