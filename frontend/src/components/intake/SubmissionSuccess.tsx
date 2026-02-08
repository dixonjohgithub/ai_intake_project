import { CheckCircle2 } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

/**
 * Success card displayed after a ticket has been submitted successfully.
 *
 * Shows a green checkmark, the ticket ID as a clickable link that opens
 * the ticket in a new tab, a thank-you body message, and a "Back to Home"
 * button that navigates to the catalog page.
 *
 * @param props.ticketId - The identifier of the created ticket (e.g., "PROJ-1234").
 * @param props.ticketUrl - The full URL to the ticket in the ticketing platform.
 * @returns The submission success card component.
 */
export function SubmissionSuccess({
  ticketId,
  ticketUrl,
}: {
  ticketId: string;
  ticketUrl: string;
}) {
  const navigate = useNavigate();

  return (
    <div className="flex flex-col items-center justify-center p-8 text-center">
      <CheckCircle2 className="text-green-500 mb-4" size={64} />

      <h2 className="text-2xl font-bold text-gray-800 mb-2">
        Your intake has been submitted!
      </h2>

      <p className="text-gray-600 mb-4">
        Ticket:{' '}
        <a
          href={ticketUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="text-[#CC0000] underline hover:text-[#A30000] font-medium"
        >
          {ticketId}
        </a>
      </p>

      <p className="text-gray-500 mb-6">
        Thank you for your submission. You can close this page.
      </p>

      <button
        onClick={() => navigate('/', { replace: true })}
        className="px-6 py-2 bg-[#CC0000] text-white rounded-lg hover:bg-[#A30000] transition-colors font-medium focus:outline-none focus:ring-2 focus:ring-[#CC0000] focus:ring-offset-2"
      >
        Back to Home
      </button>
    </div>
  );
}
