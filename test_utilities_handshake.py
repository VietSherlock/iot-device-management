"""
Unit tests for handshake functionality in utilities.py
Tests the handshake template structure and validation
"""

import json
import unittest
from datetime import datetime
import uuid

from utilities import DEFAULT_COMMANDS


class TestUtilitiesHandshake(unittest.TestCase):
    """Test handshake template in DEFAULT_COMMANDS"""

    def test_default_commands_includes_handshake_at_index_5(self):
        """Verify DEFAULT_COMMANDS has Handshake at index 5 (6th command)"""
        self.assertGreaterEqual(len(DEFAULT_COMMANDS), 6, "Should have at least 6 default commands")
        self.assertEqual(DEFAULT_COMMANDS[5]["name"], "Handshake", "6th command should be Handshake")

    def test_handshake_template_has_all_required_fields(self):
        """Verify handshake template contains all required fields"""
        handshake = DEFAULT_COMMANDS[5]
        required_fields = ["name", "payload"]
        
        for field in required_fields:
            self.assertIn(field, handshake, f"Handshake should have '{field}' field")

    def test_handshake_payload_structure(self):
        """Verify handshake payload has correct structure with all required fields"""
        handshake_payload = DEFAULT_COMMANDS[5]["payload"]
        required_payload_fields = [
            "action",
            "clientId",
            "sessionId",
            "capabilities",
            "protocolVersion",
            "timestamp"
        ]
        
        for field in required_payload_fields:
            self.assertIn(field, handshake_payload, f"Handshake payload missing '{field}'")

    def test_handshake_action_is_handshake(self):
        """Verify action field is set to 'handshake'"""
        handshake_payload = DEFAULT_COMMANDS[5]["payload"]
        self.assertEqual(handshake_payload["action"], "handshake", "Action must be 'handshake'")

    def test_handshake_protocol_version_format(self):
        """Verify protocol version is in correct format"""
        handshake_payload = DEFAULT_COMMANDS[5]["payload"]
        protocol_version = handshake_payload["protocolVersion"]
        self.assertIsInstance(protocol_version, str, "Protocol version should be string")
        self.assertRegex(protocol_version, r"^\d+\.\d+$", "Protocol version should be in X.Y format")

    def test_handshake_clientid_is_uuid(self):
        """Verify clientId is a valid UUID string"""
        handshake_payload = DEFAULT_COMMANDS[5]["payload"]
        client_id = handshake_payload["clientId"]
        self.assertIsInstance(client_id, str, "clientId should be string")
        try:
            uuid.UUID(client_id)
        except ValueError:
            self.fail(f"clientId '{client_id}' is not a valid UUID")

    def test_handshake_sessionid_is_uuid(self):
        """Verify sessionId is a valid UUID string"""
        handshake_payload = DEFAULT_COMMANDS[5]["payload"]
        session_id = handshake_payload["sessionId"]
        self.assertIsInstance(session_id, str, "sessionId should be string")
        try:
            uuid.UUID(session_id)
        except ValueError:
            self.fail(f"sessionId '{session_id}' is not a valid UUID")

    def test_handshake_capabilities_is_list(self):
        """Verify capabilities is a non-empty list"""
        handshake_payload = DEFAULT_COMMANDS[5]["payload"]
        capabilities = handshake_payload["capabilities"]
        self.assertIsInstance(capabilities, list, "Capabilities should be a list")
        self.assertGreater(len(capabilities), 0, "Capabilities list should not be empty")

    def test_handshake_timestamp_is_iso_format(self):
        """Verify timestamp is in ISO format"""
        handshake_payload = DEFAULT_COMMANDS[5]["payload"]
        timestamp = handshake_payload["timestamp"]
        self.assertIsInstance(timestamp, str, "Timestamp should be string")
        try:
            datetime.fromisoformat(timestamp)
        except (ValueError, AttributeError):
            self.fail(f"Timestamp '{timestamp}' is not in ISO format")

    def test_handshake_template_is_valid_json(self):
        """Verify handshake payload can be serialized to JSON"""
        handshake_payload = DEFAULT_COMMANDS[5]["payload"]
        try:
            json_str = json.dumps(handshake_payload)
            self.assertIsInstance(json_str, str, "Should serialize to JSON string")
            # Verify it can be deserialized back
            parsed = json.loads(json_str)
            self.assertEqual(parsed["action"], "handshake", "Roundtrip JSON should preserve action")
        except (TypeError, ValueError) as exc:
            self.fail(f"Handshake payload should be JSON serializable: {exc}")

    def test_handshake_template_payload_copy_independence(self):
        """Verify that copying the template doesn't affect the original"""
        original_payload = DEFAULT_COMMANDS[5]["payload"]
        original_client_id = original_payload["clientId"]
        
        payload_copy = original_payload.copy()
        payload_copy["clientId"] = str(uuid.uuid4())
        
        # Original should be unchanged
        self.assertEqual(original_payload["clientId"], original_client_id,
                        "Modifying copy should not affect original")

    def test_handshake_has_no_extra_commands_after_it(self):
        """Verify Handshake is the last command in DEFAULT_COMMANDS"""
        self.assertEqual(DEFAULT_COMMANDS[5]["name"], "Handshake",
                        "Handshake should be at index 5")
        self.assertEqual(len(DEFAULT_COMMANDS), 6,
                        "Handshake should be the 6th and final command")


class TestHandshakePayloadValidation(unittest.TestCase):
    """Test handshake payload validation logic"""

    def _get_valid_handshake_payload(self):
        """Helper to get a valid handshake payload"""
        return {
            "action": "handshake",
            "clientId": str(uuid.uuid4()),
            "sessionId": str(uuid.uuid4()),
            "capabilities": ["ping", "subscribe"],
            "protocolVersion": "1.0",
            "timestamp": datetime.now().isoformat()
        }

    def test_valid_handshake_payload_structure(self):
        """Verify a valid handshake payload has correct structure"""
        payload = self._get_valid_handshake_payload()
        
        required_fields = ["action", "clientId", "sessionId", "capabilities", "protocolVersion", "timestamp"]
        for field in required_fields:
            self.assertIn(field, payload, f"Valid payload should include '{field}'")

    def test_handshake_payload_with_extra_fields(self):
        """Verify handshake payload can have extra fields without breaking"""
        payload = self._get_valid_handshake_payload()
        payload["customField"] = "extra_value"
        payload["deviceInfo"] = {"os": "linux", "version": "1.0"}
        
        # Should still be valid JSON
        json_str = json.dumps(payload)
        self.assertIsNotNone(json_str, "Should serialize with extra fields")

    def test_handshake_payload_uuid_format_validation(self):
        """Verify UUID fields are in correct format"""
        payload = self._get_valid_handshake_payload()
        
        # Both UUIDs should be parseable
        try:
            uuid.UUID(payload["clientId"])
            uuid.UUID(payload["sessionId"])
        except ValueError as exc:
            self.fail(f"UUID validation failed: {exc}")


if __name__ == "__main__":
    unittest.main()
