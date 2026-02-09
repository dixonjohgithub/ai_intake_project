/**
 * Sidebar with progress ring and help tips for the intake page.
 *
 * Displays a circular SVG progress ring showing completion percentage,
 * and a help panel with guidance tips. Accepts an optional `className`
 * override for drawer rendering — when not provided, uses the default
 * desktop layout (hidden below lg, inline at lg+).
 *
 * @param props.questionsAnswered - Number of questions completed so far.
 * @param props.totalQuestions - Total number of questions in the intake.
 * @param props.className - Optional CSS class override for drawer rendering.
 * @returns The sidebar component.
 */
export function Sidebar({
  questionsAnswered,
  totalQuestions,
  className,
}: {
  questionsAnswered: number;
  totalQuestions: number;
  className?: string;
}) {
  const percentage =
    totalQuestions > 0 ? Math.round((questionsAnswered / totalQuestions) * 100) : 0;

  return (
    <aside
      className={
        className ??
        'hidden lg:block w-72 xl:w-80 border-l border-gray-200 bg-gray-50 p-6 overflow-y-auto'
      }
    >
      <ProgressRing percentage={percentage} />

      <div className="mt-6">
        <h3 className="text-sm font-bold text-gray-800 mb-2">Need Help?</h3>
        <p className="text-xs text-gray-500 mb-3">
          Our CT Intake Assistant is here to guide you through each step.
        </p>
        <ul className="space-y-2">
          {HELP_TIPS.map((tip, index) => (
            <li key={index} className="flex items-start gap-2 text-xs text-gray-600">
              <span className="text-[#CC0000] mt-0.5">&#8226;</span>
              <span>{tip}</span>
            </li>
          ))}
        </ul>
      </div>
    </aside>
  );
}

/** Static help tips displayed in the sidebar. */
const HELP_TIPS = [
  'Answer questions at your own pace',
  "Say 'I don't know' and the assistant will help",
  'Skip optional questions when prompted',
  'Your progress is automatically saved',
];

// --- SVG Progress Ring ---

/** Radius of the progress ring circle in SVG units. */
const RING_RADIUS = 54;
/** Total circumference of the progress ring. */
const RING_CIRCUMFERENCE = 2 * Math.PI * RING_RADIUS;

/**
 * Circular SVG progress ring with percentage in the center.
 *
 * Uses a stroke-dasharray/dashoffset technique to draw a partial circle.
 * The ring fills clockwise from the top with brand red.
 *
 * @param props.percentage - Completion percentage (0–100).
 * @returns The progress ring SVG element.
 */
function ProgressRing({ percentage }: { percentage: number }) {
  const offset = RING_CIRCUMFERENCE - (percentage / 100) * RING_CIRCUMFERENCE;

  return (
    <div className="flex flex-col items-center">
      <svg width="128" height="128" viewBox="0 0 128 128" aria-hidden="true">
        {/* Gray background track */}
        <circle
          cx="64"
          cy="64"
          r={RING_RADIUS}
          fill="none"
          stroke="#E5E7EB"
          strokeWidth="8"
        />
        {/* Brand red progress arc */}
        <circle
          cx="64"
          cy="64"
          r={RING_RADIUS}
          fill="none"
          stroke="#CC0000"
          strokeWidth="8"
          strokeLinecap="round"
          strokeDasharray={RING_CIRCUMFERENCE}
          strokeDashoffset={offset}
          // Rotate -90deg so the arc starts at the top
          transform="rotate(-90 64 64)"
          className="transition-all duration-500"
        />
        <text
          x="64"
          y="60"
          textAnchor="middle"
          className="fill-gray-800 text-2xl font-bold"
          style={{ fontSize: '24px' }}
        >
          {percentage}%
        </text>
        <text
          x="64"
          y="78"
          textAnchor="middle"
          className="fill-gray-500 text-xs"
          style={{ fontSize: '12px' }}
        >
          Complete
        </text>
      </svg>
    </div>
  );
}
