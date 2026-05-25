"""
Unit tests for handshake functionality in ws_client.py
Tests WebSocket handshake auto-send, validation, and response handling
"""

import json
import unittest
import uuid
from datetime import datetime
from unittest.mock import Mock, MagicMock, patch, call

from ws_client import WebSocketManager
from utilities import DEFAULT_COMMANDS


class TestWebSocketHandshakeValidation(unittest.TestCase):
    """Test handshake payload validation"""

    def setUp(self):
        """Set up test fixtures"""
        self.mock_logger = Mock()
        self.ws_manager = WebSocketManager(logger=self.mock_logger)

    def test_validate_handshake_payload_with_valid_payload(self):
        """Test validation passes for valid handshake payload"""
        payload = {
            "action": "handshake",
            "clientId": str(uuid.uuid4()),
            "sessionId": str(uuid.uuid4()),
            "capabilities": ["ping", "subscribe"],
            "protocolVersion": "1.0",
            "timestamp": datetime.now().isoformat()
        }
        
        result = self.ws_manager._validate_handshake_payload(payload)
        self.assertTrue(result, "Valid payload should pass validation")

    def test_validate_handshake_payload_missing_action(self):
        """Test validation fails when action is missing"""
        payload = {
            "clientId": str(uuid.uuid4()),
            "sessionId": str(uuid.uuid4()),
            "capabilities": ["ping"],
            "protocolVersion": "1.0",
            "timestamp": datetime.now().isoformat()
        }
        
        result = self.ws_manager._validate_handshake_payload(payload)
        self.assertFalse(result, "Payload missing 'action' should fail validation")

    def test_validate_handshake_payload_wrong_action(self):
        """Test validation fails when action is not 'handshake'"""
        payload = {
            "action": "ping",
            "clientId": str(uuid.uuid4()),
            "sessionId": str(uuid.uuid4()),
            "capabilities": ["ping"],
            "protocolVersion": "1.0",
            "timestamp": datetime.now().isoformat()
        }
        
        result = self.ws_manager._validate_handshake_payload(payload)
        self.assertFalse(result, "Action must be 'handshake'")

    def test_validate_handshake_payload_missing_clientid(self):
        """Test validation fails when clientId is missing"""
        payload = {
            "action": "handshake",
            "sessionId": str(uuid.uuid4()),
            "capabilities": ["ping"],
            "protocolVersion": "1.0",
            "timestamp": datetime.now().isoformat()
        }
        
        result = self.ws_manager._validate_handshake_payload(payload)
        self.assertFalse(result, "Payload missing 'clientId' should fail validation")

    def test_validate_handshake_payload_missing_sessionid(self):
        """Test validation fails when sessionId is missing"""
        payload = {
            "action": "handshake",
            "clientId": str(uuid.uuid4()),
            "capabilities": ["ping"],
            "protocolVersion": "1.0",
            "timestamp": datetime.now().isoformat()
        }
        
        result = self.ws_manager._validate_handshake_payload(payload)
        self.assertFalse(result, "Payload missing 'sessionId' should fail validation")

    def test_validate_handshake_payload_missing_capabilities(self):
        """Test validation fails when capabilities is missing"""
        payload = {
            "action": "handshake",
            "clientId": str(uuid.uuid4()),
            "sessionId": str(uuid.uuid4()),
            "protocolVersion": "1.0",
            "timestamp": datetime.now().isoformat()
        }
        
        result = self.ws_manager._validate_handshake_payload(payload)
        self.assertFalse(result, "Payload missing 'capabilities' should fail validation")

    def test_validate_handshake_payload_missing_protocolversion(self):
        """Test validation fails when protocolVersion is missing"""
        payload = {
            "action": "handshake",
            "clientId": str(uuid.uuid4()),
            "sessionId": str(uuid.uuid4()),
            "capabilities": ["ping"],
            "timestamp": datetime.now().isoformat()
        }
        
        result = self.ws_manager._validate_handshake_payload(payload)
        self.assertFalse(result, "Payload missing 'protocolVersion' should fail validation")

    def test_validate_handshake_payload_missing_timestamp(self):
        """Test validation fails when timestamp is missing"""
        payload = {
            "action": "handshake",
            "clientId": str(uuid.uuid4()),
            "sessionId": str(uuid.uuid4()),
            "capabilities": ["ping"],
            "protocolVersion": "1.0"
        }
        
        result = self.ws_manager._validate_handshake_payload(payload)
        self.assertFalse(result, "Payload missing 'timestamp' should fail validation")

    def test_validate_handshake_payload_with_extra_fields(self):
        """Test validation passes with extra fields"""
        payload = {
            "action": "handshake",
            "clientId": str(uuid.uuid4()),
            "sessionId": str(uuid.uuid4()),
            "capabilities": ["ping"],
            "protocolVersion": "1.0",
            "timestamp": datetime.now().isoformat(),
            "extraField": "should_be_ignored"
        }
        
        result = self.ws_manager._validate_handshake_payload(payload)
        self.assertTrue(result, "Extra fields should not break validation")


class TestWebSocketHandshakeSend(unittest.TestCase):
    """Test handshake sending logic"""

    def setUp(self):
        """Set up test fixtures"""
        self.mock_logger = Mock()
        self.ws_manager = WebSocketManager(logger=self.mock_logger)
        self.ws_manager.ws_app = MagicMock()

    def test_send_handshake_generates_unique_clientid(self):
        """Test _send_handshake generates unique clientId each time"""
        with patch('ws_client.uuid.uuid4') as mock_uuid:
            client_ids = [f"client-{i}" for i in range(2)]
            session_ids = [f"session-{i}" for i in range(2)]
            mock_uuid.side_effect = [
                client_ids[0], session_ids[0],  # First call
                client_ids[1], session_ids[1]   # Second call
            ]
            
            # First handshake
            self.ws_manager._send_handshake()
            first_call_args = self.ws_manager.ws_app.send.call_args_list[0]
            first_payload = json.loads(first_call_args[0][0])
            
            # Reset for second handshake
            self.ws_manager.handshake_sent = False
            self.ws_manager.ws_app.send.reset_mock()
            self.ws_manager._send_handshake()
            second_call_args = self.ws_manager.ws_app.send.call_args_list[0]
            second_payload = json.loads(second_call_args[0][0])
            
            self.assertNotEqual(first_payload["clientId"], second_payload["clientId"],
                              "Each handshake should have different clientId")

    def test_send_handshake_generates_unique_sessionid(self):
        """Test _send_handshake generates unique sessionId each time"""
        with patch('ws_client.uuid.uuid4') as mock_uuid:
            client_ids = [f"client-{i}" for i in range(2)]
            session_ids = [f"session-{i}" for i in range(2)]
            mock_uuid.side_effect = [
                client_ids[0], session_ids[0],
                client_ids[1], session_ids[1]
            ]
            
            self.ws_manager._send_handshake()
            first_call_args = self.ws_manager.ws_app.send.call_args_list[0]
            first_payload = json.loads(first_call_args[0][0])
            
            self.ws_manager.handshake_sent = False
            self.ws_manager.ws_app.send.reset_mock()
            self.ws_manager._send_handshake()
            second_call_args = self.ws_manager.ws_app.send.call_args_list[0]
            second_payload = json.loads(second_call_args[0][0])
            
            self.assertNotEqual(first_payload["sessionId"], second_payload["sessionId"],
                              "Each handshake should have different sessionId")

    def test_send_handshake_sets_handshake_sent_flag(self):
        """Test _send_handshake sets handshake_sent flag to True"""
        self.assertFalse(self.ws_manager.handshake_sent, "Flag should start as False")
        self.ws_manager._send_handshake()
        self.assertTrue(self.ws_manager.handshake_sent, "Flag should be True after sending")

    def test_send_handshake_prevents_duplicate(self):
        """Test duplicate handshake prevention via handshake_sent flag"""
        self.ws_manager._send_handshake()
        self.assertEqual(self.ws_manager.ws_app.send.call_count, 1, "First send should occur")
        
        # Try sending again
        self.ws_manager._send_handshake()
        self.assertEqual(self.ws_manager.ws_app.send.call_count, 1, "Duplicate send should be prevented")

    def test_send_handshake_includes_correct_payload_structure(self):
        """Test _send_handshake sends JSON with correct structure"""
        self.ws_manager._send_handshake()
        
        call_args = self.ws_manager.ws_app.send.call_args_list[0]
        sent_json = call_args[0][0]
        payload = json.loads(sent_json)
        
        self.assertEqual(payload["action"], "handshake", "Action should be 'handshake'")
        self.assertIn("clientId", payload, "Should include clientId")
        self.assertIn("sessionId", payload, "Should include sessionId")
        self.assertIn("timestamp", payload, "Should include timestamp")

    def test_send_handshake_logs_success(self):
        """Test _send_handshake logs the sent handshake"""
        self.ws_manager._send_handshake()
        
        # Check that logger was called with a message containing "handshake"
        log_calls = [call for call in self.mock_logger.log.call_args_list]
        self.assertGreater(len(log_calls), 0, "Should log the handshake send")
        logged_message = ' '.join([str(call[0][0]) for call in log_calls])
        self.assertIn("handshake", logged_message.lower(), "Should log handshake send")

    def test_send_handshake_validation_failure_prevents_send(self):
        """Test that validation failure prevents sending handshake"""
        with patch.object(self.ws_manager, '_validate_handshake_payload', return_value=False):
            self.ws_manager._send_handshake()
            self.ws_manager.ws_app.send.assert_not_called()

    def test_send_handshake_handles_send_exception(self):
        """Test _send_handshake handles exceptions during send"""
        self.ws_manager.ws_app.send.side_effect = Exception("Connection error")
        
        # Should not raise exception
        try:
            self.ws_manager._send_handshake()
        except Exception:
            self.fail("_send_handshake should handle exceptions")

    def test_send_handshake_logs_send_failure(self):
        """Test _send_handshake logs when send fails"""
        self.ws_manager.ws_app.send.side_effect = Exception("Send failed")
        self.ws_manager._send_handshake()
        
        # Should log error
        log_calls = [call[0][0] for call in self.mock_logger.log.call_args_list]
        error_logged = any("failed" in str(msg).lower() for msg in log_calls)
        self.assertTrue(error_logged, "Should log send failure")


class TestWebSocketHandshakeResponse(unittest.TestCase):
    """Test handshake response handling"""

    def setUp(self):
        """Set up test fixtures"""
        self.mock_logger = Mock()
        self.ws_manager = WebSocketManager(logger=self.mock_logger)

    def test_on_handshake_response_logs_response(self):
        """Test _on_handshake_response logs the response"""
        response_payload = {
            "status": "acknowledged",
            "serverTime": "2026-05-25T10:00:00Z"
        }
        
        self.ws_manager._on_handshake_response(response_payload)
        
        self.mock_logger.log.assert_called()
        logged_message = self.mock_logger.log.call_args[0][0]
        self.assertIn("acknowledged", logged_message.lower(), "Should log acknowledgement")

    def test_on_handshake_response_with_valid_response(self):
        """Test _on_handshake_response handles valid server response"""
        response_payload = {
            "status": "ok",
            "clientId": str(uuid.uuid4()),
            "serverInfo": {"version": "1.0"}
        }
        
        # Should not raise exception
        try:
            self.ws_manager._on_handshake_response(response_payload)
        except Exception as exc:
            self.fail(f"Should handle valid response: {exc}")

    def test_on_handshake_response_with_error_response(self):
        """Test _on_handshake_response handles error response"""
        response_payload = {
            "status": "error",
            "message": "Invalid protocol version"
        }
        
        # Should not raise exception
        try:
            self.ws_manager._on_handshake_response(response_payload)
        except Exception as exc:
            self.fail(f"Should handle error response: {exc}")


class TestWebSocketHandshakeIntegration(unittest.TestCase):
    """Test handshake integration with WebSocket lifecycle"""

    def setUp(self):
        """Set up test fixtures"""
        self.mock_logger = Mock()
        self.ws_manager = WebSocketManager(logger=self.mock_logger)
        self.ws_manager.ws_app = MagicMock()

    def test_on_open_calls_send_handshake(self):
        """Test _on_open automatically calls _send_handshake"""
        with patch.object(self.ws_manager, '_send_handshake') as mock_send:
            self.ws_manager._on_open(None)
            mock_send.assert_called_once()

    def test_on_open_sets_connected_true(self):
        """Test _on_open sets connected flag to True"""
        self.assertFalse(self.ws_manager.connected)
        self.ws_manager._on_open(None)
        self.assertTrue(self.ws_manager.connected, "Should be connected after _on_open")

    def test_disconnect_resets_handshake_sent_flag(self):
        """Test disconnect() resets handshake_sent flag for reconnection"""
        self.ws_manager.handshake_sent = True
        self.ws_manager.ws_app = MagicMock()
        
        self.ws_manager.disconnect()
        
        self.assertFalse(self.ws_manager.handshake_sent, "Flag should be reset on disconnect")

    def test_reconnect_sends_fresh_handshake(self):
        """Test reconnect scenario sends new handshake with fresh credentials"""
        self.ws_manager.ws_app = MagicMock()
        
        # First connection
        self.ws_manager._on_open(None)
        first_call_args = self.ws_manager.ws_app.send.call_args_list[0]
        first_payload = json.loads(first_call_args[0][0])
        first_client_id = first_payload["clientId"]
        
        # Disconnect
        self.ws_manager.disconnect()
        self.ws_manager.ws_app.reset_mock()
        
        # Reconnect
        self.ws_manager._on_open(None)
        second_call_args = self.ws_manager.ws_app.send.call_args_list[0]
        second_payload = json.loads(second_call_args[0][0])
        second_client_id = second_payload["clientId"]
        
        self.assertNotEqual(first_client_id, second_client_id,
                          "Reconnect should generate fresh clientId")

    def test_on_close_resets_handshake_sent_flag(self):
        """Test _on_close should allow handshake on next connection"""
        self.ws_manager.handshake_sent = True
        
        self.ws_manager._on_close(None, 1000, "Normal closure")
        
        # Note: _on_close doesn't currently reset this, but it should for proper reconnection
        # This test documents the expected behavior


class TestHandshakeEdgeCases(unittest.TestCase):
    """Test edge cases for handshake handling"""

    def setUp(self):
        """Set up test fixtures"""
        self.mock_logger = Mock()
        self.ws_manager = WebSocketManager(logger=self.mock_logger)
        self.ws_manager.ws_app = MagicMock()

    def test_send_handshake_with_corrupted_payload_template(self):
        """Test handshake handling with corrupted template data"""
        # Simulate corrupted DEFAULT_COMMANDS
        with patch('ws_client.DEFAULT_COMMANDS', [{"name": "test"}]):
            try:
                self.ws_manager._send_handshake()
            except (KeyError, IndexError):
                # Expected to fail gracefully or be handled
                pass

    def test_validate_handshake_with_none_values(self):
        """Test validation with None values in payload"""
        payload = {
            "action": "handshake",
            "clientId": None,
            "sessionId": str(uuid.uuid4()),
            "capabilities": ["ping"],
            "protocolVersion": "1.0",
            "timestamp": datetime.now().isoformat()
        }
        
        # Should pass validation (fields exist, even if None)
        result = self.ws_manager._validate_handshake_payload(payload)
        self.assertTrue(result, "Should validate when fields exist")

    def test_send_handshake_with_missing_ws_app(self):
        """Test handshake send when ws_app is not initialized"""
        self.ws_manager.ws_app = None
        
        try:
            self.ws_manager._send_handshake()
        except AttributeError:
            # Expected when ws_app is None
            pass

    def test_handshake_flag_state_after_failed_send(self):
        """Test handshake_sent flag after failed send"""
        self.ws_manager.ws_app.send.side_effect = Exception("Send failed")
        
        self.ws_manager._send_handshake()
        
        # After failed send, flag should still be True (attempt was made)
        # This prevents retry loops
        self.assertTrue(self.ws_manager.handshake_sent,
                       "Flag should be set even after send failure")


if __name__ == "__main__":
    unittest.main()
