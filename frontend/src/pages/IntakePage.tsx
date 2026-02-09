import { useCallback, useEffect, useState } from 'react';
import { useParams, useNavigate, useBlocker } from 'react-router-dom';
import { Loader2, HelpCircle, X } from 'lucide-react';
import { getSessionStatus } from '../services/api';
import { useChat } from '../hooks/useChat';
import { useChatStore } from '../stores/chatStore';
import { ChatWindow } from '../components/intake/ChatWindow';
import { StepIndicator } from '../components/intake/StepIndicator';
import { ProgressBar } from '../components/intake/ProgressBar';
import { StepContextBanner } from '../components/intake/StepContextBanner';
import { Sidebar } from '../components/intake/Sidebar';
import type { SessionStatus } from '../types';

/** Default user ID until auth is implemented. */
const DEFAULT_USER_ID = 'user-default';

/**
 * Conversational Intake page.
 *
 * Loads the session status on mount, renders the step indicator, progress bar,
 * chat window, and sidebar. Connects the chat to the backend via the useChat
 * hook and initializes the conversation by sending a greeting message to
 * trigger the agent's first response.
 *
 * If the session is not found, redirects to the catalog page.
 *
 * @returns The intake page component.
 */
export function IntakePage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const navigate = useNavigate();
  const [sessionStatus, setSessionStatus] = useState<SessionStatus | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const { sendMessage } = useChat(sessionId ?? '', DEFAULT_USER_ID);
  const messages = useChatStore((state) => state.messages);
  const isStreaming = useChatStore((state) => state.isStreaming);
  const progress = useChatStore((state) => state.progress);
  const currentStep = useChatStore((state) => state.currentStep);
  const submissionResult = useChatStore((state) => state.submissionResult);
  const chatError = useChatStore((state) => state.error);
  const errorRetryable = useChatStore((state) => state.errorRetryable);
  const lastUserMessage = useChatStore((state) => state.lastUserMessage);
  const reset = useChatStore((state) => state.reset);

  /**
   * Retries the last user message after a retryable error.
   * Clears the error state and re-sends without adding a duplicate message.
   */
  function handleRetry() {
    if (lastUserMessage) {
      useChatStore.getState().setError(null);
      sendMessage(lastUserMessage, { skipAddMessage: true });
    }
  }

  // The intake is "in progress" when messages exist and no submission result yet.
  // Used for navigation guards to warn users about leaving.
  const isIntakeInProgress = messages.length > 0 && !submissionResult;

  // React Router navigation guard — blocks in-app navigation (links, navigate())
  // while the intake is in progress. Must be declared before any useEffect that
  // references blocker to avoid temporal dead zone errors.
  const shouldBlock = useCallback(
    () => isIntakeInProgress,
    [isIntakeInProgress],
  );
  const blocker = useBlocker(shouldBlock);

  // Browser navigation guard — warns users when closing the tab or navigating
  // away via browser chrome (back button, URL bar, refresh) while intake is active
  useEffect(() => {
    if (!isIntakeInProgress) return;

    function handleBeforeUnload(e: BeforeUnloadEvent) {
      e.preventDefault();
    }

    window.addEventListener('beforeunload', handleBeforeUnload);
    return () => window.removeEventListener('beforeunload', handleBeforeUnload);
  }, [isIntakeInProgress]);

  // Escape key handler — closes the sidebar drawer and blocker dialog
  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape') {
        if (sidebarOpen) setSidebarOpen(false);
        if (blocker.state === 'blocked') blocker.reset?.();
      }
    }

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [sidebarOpen, blocker]);

  // Fetch session status on mount and send initial greeting
  useEffect(() => {
    if (!sessionId) {
      navigate('/', { replace: true });
      return;
    }

    let cancelled = false;

    async function loadSession() {
      try {
        const status = await getSessionStatus(sessionId!);

        if (cancelled) return;

        setSessionStatus(status);
        setIsLoading(false);

        // Initialize progress from session status
        useChatStore.getState().setProgress({
          answered: status.questions_answered,
          total: status.total_questions,
          currentStepIndex: status.current_step?.index ?? 0,
          steps: status.steps,
        });

        if (status.current_step) {
          useChatStore.getState().setCurrentStep({
            id: status.current_step.id,
            name: status.current_step.name,
          });
        }

        // Send a greeting message to trigger the agent's first response.
        // Only send if the conversation hasn't started yet (no messages in store).
        // Catch is needed to suppress AbortError when the component unmounts
        // before the SSE stream completes (otherwise shows as uncaught in console).
        if (useChatStore.getState().messages.length === 0) {
          sendMessage('Hello', { skipAddMessage: true }).catch(() => {});
        }
      } catch (err) {
        if (cancelled) return;

        const errorMessage =
          err instanceof Error ? err.message : 'Failed to load session';

        // 404 means the session doesn't exist — redirect to catalog
        if (errorMessage.includes('404')) {
          navigate('/', {
            replace: true,
            state: { error: 'Session not found. Please start a new intake.' },
          });
          return;
        }

        setLoadError(errorMessage);
        setIsLoading(false);
      }
    }

    loadSession();

    return () => {
      cancelled = true;
      reset();
    };
  }, [sessionId]);

  // Loading state
  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-full">
        <Loader2 className="animate-spin text-[#CC0000]" size={32} />
        <span className="ml-2 text-gray-500">Loading session...</span>
      </div>
    );
  }

  // Error state — backend unavailable or other load failure
  if (loadError) {
    // Network errors (TypeError: Failed to fetch) indicate the backend is down
    const isNetworkError =
      loadError.includes('Failed to fetch') || loadError.includes('NetworkError');

    return (
      <div className="flex flex-col items-center justify-center h-full gap-4">
        <p className="text-red-600 font-medium">
          {isNetworkError
            ? 'Backend is unavailable. Please try again later.'
            : loadError}
        </p>
        <div className="flex gap-3">
          {isNetworkError && (
            <button
              onClick={() => {
                setLoadError(null);
                setIsLoading(true);
                // Re-trigger the useEffect by forcing a re-render
                window.location.reload();
              }}
              className="px-4 py-2 bg-[#CC0000] text-white rounded-lg hover:bg-[#A30000] transition-colors focus:outline-none focus:ring-2 focus:ring-[#CC0000] focus:ring-offset-2"
            >
              Retry
            </button>
          )}
          <button
            onClick={() => navigate('/', { replace: true })}
            className="px-4 py-2 bg-gray-200 text-gray-700 rounded-lg hover:bg-gray-300 transition-colors focus:outline-none focus:ring-2 focus:ring-[#CC0000] focus:ring-offset-2"
          >
            Back to Home
          </button>
        </div>
      </div>
    );
  }

  // Derive step info for UI components
  // Clamp step index to the last step so it never exceeds the step count
  // (e.g., during review phase when all questions are answered)
  const steps = sessionStatus?.steps ?? [];
  const totalSteps = steps.length;
  const currentStepIndex = Math.min(progress.currentStepIndex, Math.max(totalSteps - 1, 0));
  const currentStepNumber = currentStepIndex + 1;
  const stepName = currentStep?.name ?? steps[currentStepIndex]?.name ?? 'Getting Started';

  return (
    <div className="flex flex-col h-full overflow-hidden bg-[#fafafa]">
      {/* Navigation blocker confirmation dialog */}
      {blocker.state === 'blocked' && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
          <div className="bg-white rounded-lg p-6 max-w-md mx-4 shadow-xl">
            <h2 className="text-lg font-bold text-gray-800 mb-2">
              Leave this intake?
            </h2>
            <p className="text-gray-600 mb-4">
              You have an intake in progress. Are you sure you want to leave?
              Your progress is saved.
            </p>
            <div className="flex justify-end gap-3">
              <button
                onClick={() => blocker.reset?.()}
                className="px-4 py-2 bg-gray-200 text-gray-700 rounded-lg hover:bg-gray-300 transition-colors focus:outline-none focus:ring-2 focus:ring-[#CC0000] focus:ring-offset-2"
              >
                Stay
              </button>
              <button
                onClick={() => blocker.proceed?.()}
                className="px-4 py-2 bg-[#CC0000] text-white rounded-lg hover:bg-[#A30000] transition-colors focus:outline-none focus:ring-2 focus:ring-[#CC0000] focus:ring-offset-2"
              >
                Leave
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Fixed top sections — never scroll */}
      <div className="flex-shrink-0">
        {/* Intake title */}
        <div className="px-4 py-3 bg-white border-b border-gray-200">
          <h1 className="text-lg font-bold text-gray-800">
            {sessionStatus?.product ?? 'Intake'}
          </h1>
          {sessionStatus?.description && (
            <p className="text-sm text-gray-500">{sessionStatus.description}</p>
          )}
        </div>

        {/* Step indicator — hidden on mobile, visible on md+ */}
        <StepIndicator steps={steps} currentStepIndex={currentStepIndex} />

        {/* Progress bar */}
        <ProgressBar
          currentStep={currentStepNumber}
          totalSteps={totalSteps || 1}
          stepName={stepName}
          questionsAnswered={progress.answered}
          totalQuestions={progress.total}
        />
      </div>

      {/* Main content area: chat + sidebar */}
      <div className="flex flex-1 overflow-hidden relative">
        <div className="flex-1 flex flex-col overflow-hidden">
          {/* Step context banner at top of chat */}
          {currentStep && (
            <StepContextBanner
              stepNumber={currentStepNumber}
              totalSteps={totalSteps || 1}
              stepName={currentStep.name}
            />
          )}
          <div className="flex-1 overflow-hidden">
            <ChatWindow
              messages={messages}
              isStreaming={isStreaming}
              onSend={sendMessage}
              submissionResult={submissionResult}
              error={chatError}
              errorRetryable={errorRetryable}
              onRetry={handleRetry}
            />
          </div>
        </div>

        {/* Desktop sidebar — inline, visible at lg+ */}
        <Sidebar
          questionsAnswered={progress.answered}
          totalQuestions={progress.total}
        />

        {/* Mobile/tablet sidebar toggle button — visible below lg */}
        <button
          onClick={() => setSidebarOpen(true)}
          aria-label="Open help sidebar"
          className="lg:hidden fixed bottom-20 right-4 z-30 w-12 h-12 rounded-full bg-[#CC0000] text-white shadow-lg flex items-center justify-center hover:bg-[#A30000] transition-colors focus:outline-none focus:ring-2 focus:ring-[#CC0000] focus:ring-offset-2"
        >
          <HelpCircle size={24} />
        </button>

        {/* Mobile/tablet sidebar drawer — slides in from right */}
        {sidebarOpen && (
          <div className="lg:hidden fixed inset-0 z-40">
            {/* Backdrop */}
            <div
              className="absolute inset-0 bg-black/50"
              onClick={() => setSidebarOpen(false)}
            />
            {/* Drawer panel */}
            <div className="absolute right-0 top-0 bottom-0 w-80 max-w-[85vw]">
              <div className="relative h-full">
                <button
                  onClick={() => setSidebarOpen(false)}
                  aria-label="Close help sidebar"
                  className="absolute top-4 right-4 z-50 text-gray-500 hover:text-gray-700 focus:outline-none focus:ring-2 focus:ring-[#CC0000] rounded"
                >
                  <X size={20} />
                </button>
                <Sidebar
                  questionsAnswered={progress.answered}
                  totalQuestions={progress.total}
                  className="h-full bg-gray-50 p-6 pt-12 overflow-y-auto"
                />
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
