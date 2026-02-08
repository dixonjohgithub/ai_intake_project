import { describe, it, expect, beforeEach } from 'vitest';
import { useChatStore } from './chatStore';
import type { SSEUIControlEvent, SSESubmissionResultEvent } from '../types';

/**
 * Unit tests for the chatStore Zustand store.
 *
 * Tests verify that all store actions correctly modify state:
 * adding messages, appending to messages, attaching UI controls,
 * setting progress/step/submission/error/streaming, and resetting.
 */

beforeEach(() => {
  useChatStore.getState().reset();
});

describe('chatStore', () => {
  describe('addUserMessage', () => {
    it('adds a user message to the messages array', () => {
      useChatStore.getState().addUserMessage('Hello');

      const { messages } = useChatStore.getState();
      expect(messages).toHaveLength(1);
      expect(messages[0].role).toBe('user');
      expect(messages[0].content).toBe('Hello');
      expect(messages[0].timestamp).toBeTruthy();
    });
  });

  describe('startAssistantMessage', () => {
    it('adds an assistant message with the initial content', () => {
      useChatStore.getState().startAssistantMessage('Welcome!');

      const { messages } = useChatStore.getState();
      expect(messages).toHaveLength(1);
      expect(messages[0].role).toBe('assistant');
      expect(messages[0].content).toBe('Welcome!');
      expect(messages[0].timestamp).toBeTruthy();
    });
  });

  describe('appendToAssistantMessage', () => {
    it('appends content to the last assistant message', () => {
      useChatStore.getState().startAssistantMessage('Hello');
      useChatStore.getState().appendToAssistantMessage(' world');

      const { messages } = useChatStore.getState();
      expect(messages).toHaveLength(1);
      expect(messages[0].content).toBe('Hello world');
    });

    it('appends to the correct message when user messages follow', () => {
      useChatStore.getState().startAssistantMessage('Question 1');
      useChatStore.getState().addUserMessage('Answer 1');
      useChatStore.getState().startAssistantMessage('Question ');
      useChatStore.getState().appendToAssistantMessage('2');

      const { messages } = useChatStore.getState();
      expect(messages).toHaveLength(3);
      expect(messages[0].content).toBe('Question 1');
      expect(messages[2].content).toBe('Question 2');
    });

    it('is a no-op when there are no assistant messages', () => {
      useChatStore.getState().addUserMessage('Hello');
      useChatStore.getState().appendToAssistantMessage(' extra');

      const { messages } = useChatStore.getState();
      expect(messages).toHaveLength(1);
      expect(messages[0].content).toBe('Hello');
    });
  });

  describe('attachUIControl', () => {
    it('attaches a UI control to the last assistant message', () => {
      useChatStore.getState().startAssistantMessage('Pick one:');

      const uiControl: SSEUIControlEvent = {
        type: 'ui_control',
        control: 'dropdown',
        options: [
          { label: 'Option A', value: 'a' },
          { label: 'Option B', value: 'b' },
        ],
        required: true,
      };

      useChatStore.getState().attachUIControl(uiControl);

      const { messages } = useChatStore.getState();
      expect(messages[0].uiControl).toEqual(uiControl);
    });
  });

  describe('setProgress', () => {
    it('updates the progress state', () => {
      useChatStore.getState().setProgress({
        answered: 3,
        total: 8,
        currentStepIndex: 1,
        steps: [],
      });

      const { progress } = useChatStore.getState();
      expect(progress.answered).toBe(3);
      expect(progress.total).toBe(8);
      expect(progress.currentStepIndex).toBe(1);
    });
  });

  describe('setCurrentStep', () => {
    it('updates the current step', () => {
      useChatStore.getState().setCurrentStep({
        id: 'project_details',
        name: 'Project Details',
      });

      const { currentStep } = useChatStore.getState();
      expect(currentStep).toEqual({
        id: 'project_details',
        name: 'Project Details',
      });
    });
  });

  describe('setSubmissionResult', () => {
    it('stores the submission result when status is submitted', () => {
      useChatStore.getState().startAssistantMessage('Submitted!');

      const result: SSESubmissionResultEvent = {
        type: 'submission_result',
        status: 'submitted',
        ticket_id: 'JIRA-123',
        ticket_url: 'https://jira.example.com/JIRA-123',
      };

      useChatStore.getState().setSubmissionResult(result);

      const { submissionResult, messages } = useChatStore.getState();
      expect(submissionResult).toEqual({
        ticketId: 'JIRA-123',
        ticketUrl: 'https://jira.example.com/JIRA-123',
      });
      expect(messages[0].submissionResult).toEqual(result);
    });

    it('sets submissionResult to null when status is error', () => {
      useChatStore.getState().startAssistantMessage('Failed');

      const result: SSESubmissionResultEvent = {
        type: 'submission_result',
        status: 'error',
        ticket_id: null,
        ticket_url: null,
      };

      useChatStore.getState().setSubmissionResult(result);

      const { submissionResult } = useChatStore.getState();
      expect(submissionResult).toBeNull();
    });
  });

  describe('setToolCallName', () => {
    it('stores the tool call name', () => {
      useChatStore.getState().setToolCallName('submit_to_jira');

      expect(useChatStore.getState().toolCallName).toBe('submit_to_jira');
    });

    it('clears the tool call name with null', () => {
      useChatStore.getState().setToolCallName('submit_to_jira');
      useChatStore.getState().setToolCallName(null);

      expect(useChatStore.getState().toolCallName).toBeNull();
    });
  });

  describe('setError', () => {
    it('sets the error message', () => {
      useChatStore.getState().setError('Something went wrong');

      expect(useChatStore.getState().error).toBe('Something went wrong');
    });

    it('clears the error with null', () => {
      useChatStore.getState().setError('Error');
      useChatStore.getState().setError(null);

      expect(useChatStore.getState().error).toBeNull();
    });
  });

  describe('setStreaming', () => {
    it('sets the streaming state', () => {
      useChatStore.getState().setStreaming(true);

      expect(useChatStore.getState().isStreaming).toBe(true);
    });

    it('clears the streaming state', () => {
      useChatStore.getState().setStreaming(true);
      useChatStore.getState().setStreaming(false);

      expect(useChatStore.getState().isStreaming).toBe(false);
    });
  });

  describe('reset', () => {
    it('resets all state to initial values', () => {
      useChatStore.getState().addUserMessage('Hello');
      useChatStore.getState().setStreaming(true);
      useChatStore.getState().setError('Error');
      useChatStore.getState().setCurrentStep({ id: 's1', name: 'Step 1' });

      useChatStore.getState().reset();

      const state = useChatStore.getState();
      expect(state.messages).toEqual([]);
      expect(state.isStreaming).toBe(false);
      expect(state.error).toBeNull();
      expect(state.currentStep).toBeNull();
      expect(state.submissionResult).toBeNull();
      expect(state.toolCallName).toBeNull();
      expect(state.progress).toEqual({
        answered: 0,
        total: 0,
        currentStepIndex: 0,
        steps: [],
      });
    });
  });
});
