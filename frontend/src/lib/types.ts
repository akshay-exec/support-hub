export type UserRole = "admin" | "customer";

export interface User {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  display_name: string;
  role: UserRole;
  role_display: string;
  company_name: string;
  phone: string;
  avatar: string | null;
  is_active: boolean;
  is_approved: boolean;
  email_notifications_enabled: boolean;
  date_joined: string;
  ticket_count?: number;
}

export interface PlatformSummary {
  platform_name: string;
  max_attachment_size_mb: number;
  require_customer_approval: boolean | null;
}

export interface AuthMeResponse {
  user: User;
  unread_notifications_count: number;
  pending_customers_count: number;
  platform: PlatformSummary;
}

export interface Application {
  id: number;
  name: string;
  slug: string;
  description: string;
  current_version: string;
  logo: string | null;
  release_info: string;
  is_active: boolean;
  ticket_count?: number;
  created_at: string;
  updated_at: string;
}

export type TicketStatus =
  | "new"
  | "acknowledged"
  | "in_progress"
  | "waiting_for_user"
  | "fixed"
  | "closed"
  | "rejected"
  | "reopened";

export type TicketPriority = "low" | "medium" | "high" | "critical";
export type TicketCategory = "bug" | "error" | "feature_request" | "general_support";

export interface TicketSummary {
  id: number;
  ticket_number: string;
  application: number;
  application_name: string;
  application_slug: string;
  customer: number;
  customer_name: string;
  customer_email: string;
  subject: string;
  category: TicketCategory;
  category_display: string;
  priority: TicketPriority;
  priority_display: string;
  status: TicketStatus;
  status_display: string;
  app_version: string;
  is_open: boolean;
  can_reopen: boolean;
  needs_admin_attention?: boolean;
  attention_reason?: "new" | "reopened" | "customer_activity" | null;
  created_at: string;
  updated_at: string;
  resolved_at: string | null;
  closed_at: string | null;
}

export interface TicketDetail extends TicketSummary {
  description: string;
  expected_result: string;
  actual_result: string;
  customer_company: string;
  customer_phone: string;
}

export interface TicketAttachment {
  id: number;
  original_filename: string;
  file_size: number;
  content_type: string;
  is_image: boolean;
  download_url: string;
  preview_url: string | null;
  created_at: string;
}

export interface TicketComment {
  id: number;
  author_name: string;
  author_is_admin: boolean;
  body: string;
  is_internal: boolean;
  attachments: TicketAttachment[];
  created_at: string;
}

export interface TicketHistoryEntry {
  id: number;
  actor_name: string;
  action: string;
  action_display: string;
  field_name: string;
  old_value: string;
  new_value: string;
  description: string;
  created_at: string;
}

export interface TicketDetailPayload {
  ticket: TicketDetail;
  comments: TicketComment[];
  attachments: TicketAttachment[];
  history: TicketHistoryEntry[];
  max_attachment_mb: number;
}

export interface NotificationItem {
  id: number;
  ticket_number: string | null;
  event_type: string;
  event_type_display: string;
  title: string;
  message: string;
  is_read: boolean;
  email_sent: boolean;
  created_at: string;
}

export interface PlatformSettings {
  platform_name: string;
  support_email: string;
  allow_customer_registration: boolean;
  require_customer_approval: boolean;
  max_attachment_size_mb: number;
  email_notifications_enabled: boolean;
  updated_at: string;
}

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface ChartDataset {
  labels: string[];
  data: number[];
}

export interface AnalyticsPayload {
  summary: {
    total_tickets: number;
    open_count: number;
    resolved_count: number;
    avg_resolution_hours: number | null;
  };
  app_rows: Array<{
    application__name: string;
    total: number;
    open_count: number;
    resolved_count: number;
  }>;
  charts: {
    status: ChartDataset;
    priority: ChartDataset;
    category: ChartDataset;
    applications: ChartDataset;
    trend: ChartDataset;
  };
}
