import asyncio
import json
import logging
import threading
import time

import websocket


class WebSocketConnectionException(Exception):
    pass


class WebSocketClient:

    def __init__(self, url, queue, token, subprotocols=None, waitsecs=120):
        self._logger = logging.getLogger("octoprint.plugins.crealitycloud")
        self._mutex = threading.RLock()
        self._url = url
        self._queue = queue
        self.reconnect_count = 0
        self.subprotocols = subprotocols
        self.token = token

        self.ws = websocket.WebSocketApp(
            self._url,
            on_message=self.on_message,
            on_open=self.on_open,
            on_close=self.on_close,
            on_error=self.on_error,
            subprotocols=self.subprotocols,
        )
        wst = threading.Thread(target=self.ws.run_forever)
        wst.daemon = True
        wst.start()

        for i in range(waitsecs * 10):  # Give it up to 120s for ws hand-shaking to finish
            if self.connected():
                return
            time.sleep(0.1)
        self.ws.close()
        raise WebSocketConnectionException(
            "Not connected to websocket server after {}s".format(waitsecs)
        )

    @staticmethod
    def _redact(data):
        try:
            obj = json.loads(data)
            if isinstance(obj, dict):
                return json.dumps({"action": obj.get("action"), "to": obj.get("to")})
        except Exception:
            pass
        return "<%d chars>" % len(str(data))

    def send(self, data, as_binary=False):
        self._logger.info("ws send %s", self._redact(data))
        with self._mutex:
            if self.connected():
                if as_binary:
                    self.ws.send(data, opcode=websocket.ABNF.OPCODE_BINARY)
                else:
                    self.ws.send(data)

    def connected(self):
        with self._mutex:
            return self.ws.sock and self.ws.sock.connected

    def close(self):
        with self._mutex:
            self.ws.keep_running = False
            self.ws.close()

    def on_error(self, ws, error):
        if isinstance(
            error,
            (ConnectionRefusedError, websocket.WebSocketConnectionClosedException),
        ):
            self.close()
            self._logger.info("websocket closed, reconnecting (attempt %d)", self.reconnect_count)
            self.reconnect_count += 1
            if self.reconnect_count < 100:
                self.connection_tmp(ws)
        else:
            self._logger.info("websocket error: %s", error)

    def on_message(self, ws, msg):
        try:
            obj = json.loads(msg)
            summary = {
                "action": obj.get("action"),
                "from": obj.get("from"),
                "type": (obj.get("sdpMessage") or {}).get("type"),
                "len": len(msg),
            }
        except Exception:
            summary = {"len": len(msg)}
        self._logger.info("ws recv %s", summary)
        obj = json.loads(msg)
        action = obj.get("action")
        if action != "join":
            self._queue.put(msg)

    def on_close(self, ws, status, msg):
        self._logger.info("ws close: %s %s", status, msg)

    def on_open(self, ws):
        data = {
            "action": "join",
            "to": "server",
            "clientCtx": {
                "device_brand": "raspberry",
                "os_version": "linux",
                "platform_type": 1,
                "app_version": "v1.1.2",
            },
            "token": {
                "jwtToken": self.token,
            },
        }
        ws.send(json.dumps(data))

    def connection_tmp(self, ws):
        ws = websocket.WebSocketApp(
            self._url,
            on_message=self.on_message,
            on_open=self.on_open,
            on_close=self.on_close,
            on_error=self.on_error,
            subprotocols=self.subprotocols,
        )
        self.ws = ws
        try:
            wst = threading.Thread(target=ws.run_forever)
            wst.daemon = True
            wst.start()
        except KeyboardInterrupt:
            ws.close()
        except Exception as e:
            self._logger.info("websocket reconnect error: %s", e)
            ws.close()

    def token_update(self, token):
        self.token = str(token)
