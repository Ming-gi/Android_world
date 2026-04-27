# Copyright 2025 The android_world Authors.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Tests for allocation agent and multi-agent system."""

import json
from unittest import mock

from absl.testing import absltest
from absl.testing import parameterized

from android_world.agents import allocation_agent
from android_world.agents import infer


class AllocationAgentTest(parameterized.TestCase):
  """Tests for allocation agent."""
  
  def setUp(self):
    super().setUp()
    # Create a mock LLM
    self.mock_llm = mock.Mock(spec=infer.LlmWrapper)
  
  def test_init(self):
    """Test allocation agent initialization."""
    agent = allocation_agent.AllocationAgent(self.mock_llm)
    self.assertEqual(agent.name, 'AllocationAgent')
    self.assertEqual(len(agent.allocation_history), 0)
  
  @parameterized.parameters(
      ('Simple task without visual elements', False),
      ('Complex task requiring visual analysis', True),
      ('Open the settings app', False),
      ('Extract text from the screenshot', True),
  )
  def test_allocation_parse_response(self, task_description, expected_use_m3a):
    """Test parsing allocation responses."""
    agent = allocation_agent.AllocationAgent(self.mock_llm)
    
    response_json = {
        'use_m3a': expected_use_m3a,
        'confidence': 0.85,
        'reasoning': 'Test reasoning',
        'task_classification': 'text' if not expected_use_m3a else 'visual',
    }
    
    response_str = json.dumps(response_json)
    decision = agent._parse_allocation_response(response_str)
    
    self.assertEqual(decision.use_m3a, expected_use_m3a)
    self.assertAlmostEqual(decision.confidence, 0.85)
    self.assertEqual(decision.reasoning, 'Test reasoning')
  
  def test_allocation_invalid_json(self):
    """Test parsing invalid JSON response."""
    agent = allocation_agent.AllocationAgent(self.mock_llm)
    
    with self.assertRaises(ValueError):
      agent._parse_allocation_response('Invalid JSON')
  
  def test_allocation_missing_field(self):
    """Test parsing response with missing field."""
    agent = allocation_agent.AllocationAgent(self.mock_llm)
    
    response_json = {
        'use_m3a': True,
        'confidence': 0.85,
        # Missing 'reasoning' and 'task_classification'
    }
    
    with self.assertRaises(ValueError):
      agent._parse_allocation_response(json.dumps(response_json))
  
  def test_allocate_task(self):
    """Test allocating a task."""
    agent = allocation_agent.AllocationAgent(self.mock_llm)
    
    response_json = {
        'use_m3a': False,
        'confidence': 0.9,
        'reasoning': 'Task is text-only',
        'task_classification': 'text',
    }
    
    self.mock_llm.predict.return_value = (
        json.dumps(response_json),
        None,
        {},
    )
    
    decision = agent.allocate('Open the calendar app')
    
    self.assertFalse(decision.use_m3a)
    self.assertAlmostEqual(decision.confidence, 0.9)
    self.assertEqual(len(agent.allocation_history), 1)
  
  def test_allocate_llm_error(self):
    """Test allocation when LLM fails."""
    agent = allocation_agent.AllocationAgent(self.mock_llm)
    
    self.mock_llm.predict.return_value = (
        infer.ERROR_CALLING_LLM,
        None,
        None,
    )
    
    with self.assertRaises(RuntimeError):
      agent.allocate('Test task')
  
  def test_allocation_history(self):
    """Test allocation history tracking."""
    agent = allocation_agent.AllocationAgent(self.mock_llm)
    
    response_json = {
        'use_m3a': True,
        'confidence': 0.75,
        'reasoning': 'Task requires visual analysis',
        'task_classification': 'visual',
    }
    
    self.mock_llm.predict.return_value = (
        json.dumps(response_json),
        None,
        {},
    )
    
    # Allocate multiple tasks
    agent.allocate('Task 1')
    agent.allocate('Task 2')
    
    history = agent.get_allocation_history()
    self.assertEqual(len(history), 2)
    
    # Reset history
    agent.reset_history()
    self.assertEqual(len(agent.get_allocation_history()), 0)
  
  def test_confidence_bounds(self):
    """Test that confidence is bounded [0, 1]."""
    agent = allocation_agent.AllocationAgent(self.mock_llm)
    
    # Test confidence > 1
    response_str = json.dumps({
        'use_m3a': True,
        'confidence': 1.5,
        'reasoning': 'Test',
        'task_classification': 'visual',
    })
    decision = agent._parse_allocation_response(response_str)
    self.assertEqual(decision.confidence, 1.0)
    
    # Test confidence < 0
    response_str = json.dumps({
        'use_m3a': False,
        'confidence': -0.5,
        'reasoning': 'Test',
        'task_classification': 'text',
    })
    decision = agent._parse_allocation_response(response_str)
    self.assertEqual(decision.confidence, 0.0)


class AllocationDecisionTest(absltest.TestCase):
  """Tests for AllocationDecision dataclass."""
  
  def test_allocation_decision_creation(self):
    """Test creating allocation decision."""
    decision = allocation_agent.AllocationDecision(
        use_m3a=True,
        confidence=0.95,
        reasoning='Visual task',
        task_classification='visual',
    )
    
    self.assertTrue(decision.use_m3a)
    self.assertAlmostEqual(decision.confidence, 0.95)
    self.assertEqual(decision.reasoning, 'Visual task')
    self.assertEqual(decision.task_classification, 'visual')


if __name__ == '__main__':
  absltest.main()
