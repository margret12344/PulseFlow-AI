import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Check, Send } from 'lucide-react';
import { useForm } from 'react-hook-form';
import { Link, useNavigate } from 'react-router-dom';
import type { z } from 'zod';
import { api } from '@/api/endpoints';
import { syncTicket, useLocations } from '@/api/queries';
import type { Ticket, TicketInput } from '@/api/types';
import { ErrorNotice, Field, PageHeading, Section, useFeedback } from '@/components/common';
import { Button } from '@/components/ui/button';
import { useAuth } from '@/features/auth/session';
import { ticketRef } from '@/lib/utils';
import { ticketFormSchema } from './rules';

export function TicketForm({ ticket, onDone }: { ticket?: Ticket; onDone?: () => void }) {
  const queryClient = useQueryClient();
  const locations = useLocations();
  const notify = useFeedback();
  const { session } = useAuth();
  const navigate = useNavigate();
  const form = useForm({ resolver: zodResolver(ticketFormSchema), defaultValues: { description: ticket?.description ?? '', location_id: ticket?.location_id ?? '' } });
  const { errors, isSubmitting } = form.formState;
  const mutation = useMutation({ mutationFn: (input: Partial<TicketInput>) => ticket ? api.updateTicket(ticket.id, input) : api.createTicket(input as TicketInput), onSuccess: (result) => {
    if (ticket || session?.role !== 'support') syncTicket(queryClient, result);
    else void queryClient.invalidateQueries({ queryKey: ['tickets'] });
    if (ticket) { notify('Ticket details saved.'); onDone?.(); return; }
    notify(`Ticket ${ticketRef(result.id)} submitted.`);
    void navigate(session?.role === 'support' ? '/tickets' : `/tickets/${result.id}`);
  } });

  async function submit(values: z.infer<typeof ticketFormSchema>) {
    const input = { description: values.description, location_id: values.location_id || null };
    if (ticket) {
      const changes: Partial<TicketInput> = {};
      if (input.description !== ticket.description) changes.description = input.description;
      if (input.location_id !== ticket.location_id) changes.location_id = input.location_id;
      if (!Object.keys(changes).length) { notify('No changes to save.'); onDone?.(); return; }
      await mutation.mutateAsync(changes).catch(() => undefined);
    } else {
      await mutation.mutateAsync(input).catch(() => undefined);
    }
  }

  return <form className="form-grid" noValidate onSubmit={form.handleSubmit(submit)}>
    <Field id="ticket-description" label="Issue description" hint="Describe what happened and which system is affected. Do not include patient details or passwords." error={errors.description?.message}>
      <textarea id="ticket-description" dir="auto" rows={6} maxLength={10_000} placeholder="Example: The label printer in the radiology workroom is offline…" aria-invalid={!!errors.description} aria-describedby="ticket-description-help" {...form.register('description')} />
    </Field>
    <Field id="ticket-location" label="Location (optional)" error={errors.location_id?.message}>
      <select id="ticket-location" aria-invalid={!!errors.location_id} aria-describedby={errors.location_id && 'ticket-location-help'} disabled={locations.isPending || locations.isError} {...form.register('location_id')}>
        <option value="">{locations.isPending ? 'Loading locations…' : 'No location selected'}</option>
        {ticket?.location_id && !locations.data?.some(({ id }) => id === ticket.location_id) && <option value={ticket.location_id}>Current location</option>}
        {locations.data?.map(({ id, name }) => <option key={id} value={id}>{name}</option>)}
      </select>
    </Field>
    {locations.isError && <ErrorNotice error={locations.error} retry={() => void locations.refetch()} />}
    <ErrorNotice error={mutation.error} />
    <div className="form-actions">
      {ticket ? <Button variant="outline" onClick={onDone} disabled={isSubmitting}>Cancel</Button> : <Button asChild variant="outline"><Link to="/tickets">Cancel</Link></Button>}
      <Button type="submit" disabled={isSubmitting}>{ticket ? <Check size={16} /> : <Send size={16} />}{isSubmitting ? 'Saving…' : ticket ? 'Save changes' : 'Submit ticket'}</Button>
    </div>
  </form>;
}

export function NewTicket() {
  return <>
    <PageHeading back={{ to: '/tickets', label: 'Back to tickets' }} title="New ticket" description="Report a hospital IT issue to the service desk." />
    <Section title="Issue details" description="Add enough context for the team to begin triage." className="form-panel">
      <div className="section-body"><TicketForm /></div>
    </Section>
  </>;
}
