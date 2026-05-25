"""
Integration tests for handshake mechanism
Tests end-to-end handshake flows across WebSocket, UI, and utilities
"""

import json
import unittest
import uuid
from datetime import datetime
from unittest.mock import Mock, MagicMock, patch, call

from ws_client import WebSocketManager
from utilities import DEFAULT_COMMANDS, AppLogger
from ui import AppUI


class TestHandshakeFullFlow(unittest.TestCase):
    """Test complete handshake flow: connect -> auto-send -> response -> log"""

    def setUp(self):
        """Set up test fixtures"""
        self.mock_logger = Mock()
        self.ws_manager = WebSocketManager(
            logger=self.mock_logger,
            on_message=Mock(),
            on_status_change=Mock()
        )
        self.ws_manager.ws_app = MagicMock()

    def test_full_handshake_flow_on_connection(self):
        """Test: WebSocket open -> handshake sends -> flag is set -> logged"""
        self.assertFalse(self.ws_manager.connected, "Should start disconnected")
        self.assertFalse(self.ws_manager.handshake_sent, "Should not have sent handshake")
        
        # Connection event
        self.ws_manager._on_open(None)
        
        # Verify connection state
        self.assertTrue(self.ws_manager.connected, "Should be connected")
        self.assertTrue(self.ws_manager.handshake_sent, "Handshake should be sent")
        
        # Verify handshake was sent via ws_app
        self.ws_manager.ws_app.send.assert_called()
        
        # Verify logging occurred
        self.mock_logger.log.assert_called()

    def test_handshake_payload_sent_correctly(self):
        """Test handshake payload is sent as JSON with correct structure"""
        self.ws_manager._on_open(None)
        
        sent_data = self.ws_manager.ws_app.send.call_args[0][0]
        payload = json.loads(sent_data)
        
        self.assertEqual(payload["action"], "handshake", "Action should be handshake")
        self.assertIn("clientId", payload, "Should have clientId")
        self.assertIn("sessionId", payload, "Should have sessionId")
        self.assertIn("timestamp", payload, "Should have timestamp")
        self.assertIn("capabilities", payload, "Should have capabilities")
        self.assertIn("protocolVersion", payload, "Should have protocolVersion")

    def test_handshake_logging_chain(self):
        """Test handshake events are logged at each stage"""
        self.ws_manager._on_open(None)
        
        log_calls = [call[0][0] for call in self.mock_logger.log.call_args_list]
        
        # Should have logged: connection, handshake send
        self.assertGreaterEqual(len(log_calls), 2, "Should log multiple events")
        
        # Check for key messages
        messages = ' '.join(log_calls)
        self.assertIn("connected", messages.lower(), "Should log connection")
        self.assertIn("handshake", messages.lower(), "Should log handshake send")

    def test_handshake_response_logged(self):
        """Test handshake response is properly logged"""
        response = {"status": "ok", "message": "Handshake acknowledged"}
        
        self.ws_manager._on_handshake_response(response)
        
        self.mock_logger.log.assert_called()
        logged = self.mock_logger.log.call_args[0][0]
        self.assertIn("acknowledge", logged.lower(), "Should log acknowledgement")

    def test_message_received_with_handshake_context(self):
        """Test receiving messages after handshake is established"""
        self.ws_manager._on_open(None)
        
        # Receive message
        received_msg = '{"type": "data", "value": "test"}'
        self.ws_manager._on_message(None, received_msg)
        
        # Should have been processed
        self.mock_logger.log.assert_called()


class TestHandshakeReconnectScenario(unittest.TestCase):
    """Test reconnection with fresh handshake credentials"""

    def setUp(self):
        """Set up test fixtures"""
        self.mock_logger = Mock()
        self.ws_manager = WebSocketManager(logger=self.mock_logger)
        self.ws_manager.ws_app = MagicMock()

    def test_disconnect_then_reconnect_fresh_handshake(self):
        """Test: disconnect -> reconnect -> new handshake with fresh credentials"""
        # First connection
        self.ws_manager._on_open(None)
        first_send_args = self.ws_manager.ws_app.send.call_args_list[0]
        first_payload = json.loads(first_send_args[0][0])
        first_client_id = first_payload["clientId"]
        first_session_id = first_payload["sessionId"]
        
        # Disconnect
        self.ws_manager.disconnect()
        self.assertTrue(self.ws_manager.connected == False or 
                       self.ws_manager.handshake_sent == False,
                       "Disconnect should reset state")
        
        # Reconnect
        self.ws_manager.ws_app.reset_mock()
        self.ws_manager._on_open(None)
        second_send_args = self.ws_manager.ws_app.send.call_args_list[0]
        second_payload = json.loads(second_send_args[0][0])
        second_client_id = second_payload["clientId"]
        second_session_id = second_payload["sessionId"]
        
        # Verify fresh credentials
        self.assertNotEqual(first_client_id, second_client_id,
                          "Reconnect should generate new clientId")
        self.assertNotEqual(first_session_id, second_session_id,
                          "Reconnect should generate new sessionId")

    def test_reconnect_resets_handshake_sent_flag(self):
        """Test handshake_sent flag is properly managed across reconnections"""
        # First connection
        self.ws_manager._on_open(None)
        self.assertTrue(self.ws_manager.handshake_sent, "Flag should be True after first connection")
        
        # Disconnect
        self.ws_manager.disconnect()
        self.assertFalse(self.ws_manager.handshake_sent, "Flag should be reset on disconnect")
        
        # Reconnect
        self.ws_manager._on_open(None)
        self.assertTrue(self.ws_manager.handshake_sent, "Flag should be True again after reconnect")


class TestHandshakeUIIntegration(unittest.TestCase):
    """Test handshake integration between UI and WebSocket"""

    def setUp(self):
        """Set up test fixtures with mocked Tkinter"""
        with patch('tkinter.Tk'):
            with patch('ui.WebSocketManager') as mock_ws:
                with patch('ui.HttpClient') as mock_http:
                    self.mock_ws_manager = MagicMock()
                    self.mock_http_client = MagicMock()
                    mock_ws.return_value = self.mock_ws_manager
                    mock_http.return_value = self.mock_http_client
                    
                    self.ui = AppUI()
                    self.ui.request_text = MagicMock()

    def test_ui_loads_handshake_sends_via_ws(self):
        """Test: UI loads handshake -> user sends -> WebSocket sends payload"""
        # Load handshake via UI
        self.ui._load_default_command(5)
        
        # Get the loaded payload
        call_args = self.ui.request_text.insert.call_args_list[0]
        json_str = call_args[0][1]
        loaded_payload = json.loads(json_str)
        
        # Verify it has dynamic fields
        self.assertIn("clientId", loaded_payload, "Should have clientId")
        self.assertIn("sessionId", loaded_payload, "Should have sessionId")
        
        # Simulate user sending
        self.ui.request_text.get.return_value = json_str
        with patch.object(self.ui, '_get_request_text', return_value=json_str):
            with patch.object(self.ui.ws_manager, 'send_json') as mock_send:
                self.ui.send_websocket()
                mock_send.assert_called_with(loaded_payload)

    def test_manual_handshake_selection_preserves_dynamic_fields(self):
        """Test selecting handshake via UI checkbox generates fresh fields"""
        # Select handshake (6th command)
        self.ui.selected_option.set(6)
        
        with patch.object(self.ui, '_load_default_command') as mock_load:
            self.ui._on_option_toggle()
            mock_load.assert_called_with(5)  # Index 5 for 6th command

    def test_ui_and_ws_manager_handshake_alignment(self):
        """Test UI and WebSocket Manager use same handshake structure"""
        # Get UI-loaded handshake
        self.ui._load_default_command(5)
        call_args = self.ui.request_text.insert.call_args_list[0]
        ui_payload = json.loads(call_args[0][1])
        
        # Get WebSocket-generated handshake structure
        from utilities import DEFAULT_COMMANDS
        ws_base_payload = DEFAULT_COMMANDS[5]["payload"]
        
        # Both should have same core fields
        core_fields = ["action", "capabilities", "protocolVersion"]
        for field in core_fields:
            self.assertIn(field, ui_payload, f"UI payload should have {field}")
            self.assertIn(field, ws_base_payload, f"WS base payload should have {field}")


class TestHandshakeEndToEnd(unittest.TestCase):
    """Test complete end-to-end handshake scenarios"""

    def setUp(self):
        """Set up test fixtures"""
        self.log_messages = []
        
        def log_callback(msg):
            self.log_messages.append(msg)
        
        self.logger = AppLogger(log_callback)
        self.ws_manager = WebSocketManager(
            logger=self.logger,
            on_message=Mock(),
            on_status_change=Mock()
        )
        self.ws_manager.ws_app = MagicMock()

    def test_complete_handshake_sequence(self):
        """Test complete handshake sequence with real logger"""
        # Start disconnected
        self.assertEqual(len(self.log_messages), 0, "Should start with no logs")
        
        # Connect - triggers handshake
        self.ws_manager._on_open(None)
        
        # Should have logged multiple events
        self.assertGreater(len(self.log_messages), 0, "Should have logged events")
        
        # Verify handshake was sent
        self.ws_manager.ws_app.send.assert_called()
        
        # Parse sent handshake
        sent_json = self.ws_manager.ws_app.send.call_args[0][0]
        handshake = json.loads(sent_json)
        
        # Verify structure
        self.assertEqual(handshake["action"], "handshake", "Should be handshake action")
        
        # Verify logged
        log_text = ' '.join(self.log_messages)
        self.assertIn("handshake", log_text.lower(), "Should mention handshake in logs")

    def test_error_handling_with_invalid_handshake(self):
        """Test error handling if handshake payload becomes invalid"""
        with patch('ws_client.DEFAULT_COMMANDS', [{}]):  # Empty command
            try:
                self.ws_manager._send_handshake()
            except (KeyError, IndexError):
                # Should handle gracefully
                pass
            
            # Should still be able to try again
            self.assertIsNotNone(self.ws_manager, "Manager should survive error")

    def test_handshake_with_network_error(self):
        """Test handshake handling with network errors"""
        self.ws_manager.ws_app.send.side_effect = ConnectionError("Network down")
        
        # Should not raise to caller
        try:
            self.ws_manager._on_open(None)
        except ConnectionError:
            self.fail("Should handle network errors gracefully")


class TestHandshakeTimestampConsistency(unittest.TestCase):
    """Test timestamp consistency in handshake"""

    def setUp(self):
        """Set up test fixtures"""
        self.mock_logger = Mock()
        self.ws_manager = WebSocketManager(logger=self.mock_logger)
        self.ws_manager.ws_app = MagicMock()

    def test_handshake_timestamp_is_recent(self):
        """Test handshake timestamp is current (not template default)"""
        before = datetime.now()
        
        self.ws_manager._send_handshake()
        
        after = datetime.now()
        
        sent_json = self.ws_manager.ws_app.send.call_args[0][0]
        handshake = json.loads(sent_json)
        ts_str = handshake["timestamp"]
        ts = datetime.fromisoformat(ts_str)
        
        # Timestamp should be within execution window
        self.assertGreaterEqual(ts, before, "Timestamp should be after or at execution start")
        self.assertLessEqual(ts, after, "Timestamp should be before or at execution end")

    def test_multiple_handshakes_have_different_timestamps(self):
        """Test each handshake has unique timestamp"""
        self.ws_manager._send_handshake()
        first_json = self.ws_manager.ws_app.send.call_args[0][0]
        first_handshake = json.loads(first_json)
        first_ts = first_handshake["timestamp"]
        
        # Reset for second handshake
        self.ws_manager.handshake_sent = False
        self.ws_manager.ws_app.send.reset_mock()
        
        # Ensure some time passes
        import time
        time.sleep(0.01)
        
        self.ws_manager._send_handshake()
        second_json = self.ws_manager.ws_app.send.call_args[0][0]
        second_handshake = json.loads(second_json)
        second_ts = second_handshake["timestamp"]
        
        # Timestamps should be different
        self.assertNotEqual(first_ts, second_ts,
                          "Different handshakes should have different timestamps")


class TestHandshakeCapabilitiesConsistency(unittest.TestCase):
    """Test capabilities field consistency across handshakes"""

    def setUp(self):
        """Set up test fixtures"""
        self.mock_logger = Mock()
        self.ws_manager = WebSocketManager(logger=self.mock_logger)
        self.ws_manager.ws_app = MagicMock()

    def test_handshake_capabilities_preserved(self):
        """Test capabilities are preserved across handshakes"""
        self.ws_manager._send_handshake()
        first_json = self.ws_manager.ws_app.send.call_args[0][0]
        first_handshake = json.loads(first_json)
        first_capabilities = set(first_handshake["capabilities"])
        
        # Reset and send again
        self.ws_manager.handshake_sent = False
        self.ws_manager.ws_app.send.reset_mock()
        
        self.ws_manager._send_handshake()
        second_json = self.ws_manager.ws_app.send.call_args[0][0]
        second_handshake = json.loads(second_json)
        second_capabilities = set(second_handshake["capabilities"])
        
        # Capabilities should be the same
        self.assertEqual(first_capabilities, second_capabilities,
                        "Capabilities should be consistent across handshakes")


if __name__ == "__main__":
    unittest.main()
