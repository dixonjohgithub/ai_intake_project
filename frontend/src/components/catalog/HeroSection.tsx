/**
 * Hero banner displayed at the top of the Intake Catalog landing page.
 *
 * Renders a full-width section with a forest/mountain background image and
 * a dark gradient overlay for text readability. Contains the main heading
 * and a subtitle prompt.
 *
 * A dark fallback backgroundColor ensures text is readable while the image loads.
 *
 * @returns The hero section component.
 */
export function HeroSection() {
  return (
    <section
      className="relative bg-cover bg-center min-h-[280px] flex items-center px-6"
      style={{
        backgroundImage: `url('/images/header-forest.jpeg')`,
        backgroundColor: '#1a3a2a',
      }}
    >
      {/* Dark overlay — darker on left for text readability, lighter on right */}
      <div
        className="absolute inset-0"
        style={{
          background: 'linear-gradient(to right, rgba(0, 0, 0, 0.7), rgba(0, 0, 0, 0.3))',
        }}
      />
      <div className="relative max-w-4xl mx-auto text-center w-full py-16">
        <h2 className="text-3xl md:text-4xl font-bold text-white mb-4 leading-tight">
          CT Intake Platform
        </h2>
        <p className="text-lg text-white/75">
          How can we help you today?
        </p>
      </div>
    </section>
  );
}
