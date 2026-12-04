export type Role = 'admin' | 'support' | 'requester';
export const ticketStatuses = ['Open', 'Assigned', 'In Progress', 'Resolved', 'Closed'] as const;
export type TicketStatus = typeof ticketStatuses[number];
export const priorities = ['Low', 'Medium', 'High', 'Critical'] as const;
export type Priority = typeof priorities[number];
export type Ref = { id: string; name: string };
export type Department = Ref & { description: string | null };
export type Location = Department;
export type Category = Ref & { default_department_id: string | null };

export interface User {
  id: string;
  full_name: string;
  email: string;
  department_id: string | null;
  is_active: boolean;
}

export interface UserCreate {
  full_name: string;
  email: string;
  password: string;
  role: Exclude<Role, 'admin'>;
  department_id: string | null;
}

export interface Ticket {
  id: string;
  description: string;
  status: string;
  priority: string | null;
  category_id: string | null;
  location_id: string | null;
  assigned_department_id: string | null;
  created_at: string;
  resolved_at: string | null;
}

export type TicketInput = Pick<Ticket, 'description' | 'location_id'>;
export type TicketFilters = Partial<Record<'search' | 'status' | 'priority' | 'category_id' | 'department_id' | 'location_id', string>>;
export type Page = { offset: number; limit: number };

export interface TicketEvent {
  id: string;
  ticket_id: string;
  event_type: string;
  old_values: Record<string, unknown> | null;
  new_values: Record<string, unknown> | null;
  created_at: string;
}

export interface Assignment {
  id: string;
  ticket_id: string;
  department_id: string;
  assigned_by: string | null;
  assigned_at: string;
  ended_at: string | null;
}

export type Decision = 'approved' | 'corrected' | 'rejected';
export type ReviewInput = {
  decision: Decision;
  corrected_category_id?: string | null;
  corrected_priority?: Priority | null;
  review_notes?: string | null;
};

export interface Review extends Omit<ReviewInput, 'decision' | 'corrected_priority'> {
  id: string;
  analysis_id: string;
  reviewer_id: string | null;
  decision: string;
  corrected_priority: string | null;
  reviewed_at: string;
}

export interface Analysis {
  id: string;
  ticket_id: string;
  predicted_category_id: string | null;
  predicted_priority: string | null;
  confidence_score: number | null;
  reasoning: string | null;
  extracted_data: Record<string, unknown> | null;
  model_name: string | null;
  model_version: string | null;
  created_at: string;
}

export type AnalysisDetail = Analysis & { review: Review | null };
