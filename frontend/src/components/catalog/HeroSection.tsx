/**
 * Hero banner displayed at the top of the Intake Catalog landing page.
 *
 * Renders a full-width section with a background image (or gradient fallback)
 * and a dark overlay for text readability. Contains the main heading,
 * a personalized welcome line, and a subtitle prompt.
 *
 * The background image path is /images/hero-bg.jpg. If it fails to load,
 * the CSS gradient fallback provides a similar dark nature-inspired look.
 *
 * @returns The hero section component.
 */
export function HeroSection() {
  return (
    <section
      className="relative bg-cover bg-center py-16 px-6"
      style={{
        backgroundImage: `linear-gradient(rgba(0, 0, 0, 0.6), rgba(0, 0, 0, 0.6)), url('/images/hero-bg.jpg')`,
        backgroundColor: '#1a3a2a',
      }}
    >
      <div className="max-w-4xl mx-auto text-center">
        <h2 className="text-3xl md:text-4xl font-bold text-white mb-4 leading-tight">
          GenAI, Automation, and Data Analytics
          <br />
          Intake Management
        </h2>
        <p className="text-xl text-white/90 mb-2">
          Welcome, User!
        </p>
        <p className="text-lg text-white/75">
          How can we help you today?
        </p>
      </div>
    </section>
  );
}
