import type { LucideIcon } from 'lucide-react';
import {
  Sparkles,
  BarChart3,
  Settings,
  Headphones,
  Code,
  Shield,
  Database,
  Users,
  Brain,
  Cloud,
  FileCheck,
  Zap,
  FileText,
} from 'lucide-react';

/**
 * Maps icon string identifiers from the backend config to Lucide icon components.
 *
 * Each intake config specifies an icon name (e.g., "sparkles", "chart-bar").
 * This map resolves those names to the corresponding Lucide React component.
 * Use getIconComponent() to look up an icon with a fallback to the default.
 */
export const ICON_MAP: Record<string, LucideIcon> = {
  'sparkles': Sparkles,
  'chart-bar': BarChart3,
  'cog': Settings,
  'headphones': Headphones,
  'code': Code,
  'shield': Shield,
  'database': Database,
  'users': Users,
  'brain': Brain,
  'cloud': Cloud,
  'file-check': FileCheck,
  'zap': Zap,
};

/** The fallback icon used when a config specifies an unknown icon name. */
export const DEFAULT_ICON: LucideIcon = FileText;

/**
 * Resolves an icon string identifier to a Lucide icon component.
 *
 * Looks up the icon name in the predefined map. If the name is not
 * recognized, returns the FileText default icon.
 *
 * @param iconName - The icon identifier from the backend config (e.g., "sparkles").
 * @returns The corresponding Lucide icon component.
 */
export function getIconComponent(iconName: string): LucideIcon {
  return ICON_MAP[iconName] ?? DEFAULT_ICON;
}
