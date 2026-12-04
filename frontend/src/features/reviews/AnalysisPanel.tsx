import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Sparkles } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useForm, useWatch } from 'react-hook-form';
import { z } from 'zod';
import { ApiError } from '@/api/client';
import { api } from '@/api/endpoints';
import { ticketQuery } from '@/api/queries';
import { priorities, type AnalysisDetail, type Category, type ReviewInput, type Ticket } from '@/api/types';
import { Badge, Empty, ErrorNotice, Field, Loading, Refresh, Section, useFeedback } from '@/components/common';
import { Button } from '@/components/ui/button';
import { formatDate, lookup } from '@/lib/utils';
import { optionalId } from '@/features/tickets/rules';

const decisionOptions = { approved: 'Approve suggestion', corrected: 'Correct category or priority', rejected: 'Reject suggestion' };
const schema = z.object({
  decision: z.enum(['', 'approved', 'corrected', 'rejected']).refine((value) => !!value, 'Choose a decision.'),
  corrected_category_id: optionalId,
  corrected_priority: z.enum(['', ...priorities]),
  review_notes: z.string().trim().max(5000, 'Use 5,000 characters or fewer.'),
}).refine((value) => value.decision !== 'corrected' || !!value.corrected_category_id || !!value.corrected_priority, {
  path: ['corrected_category_id'], message: 'Select a category or priority to correct.',
});

const analysisKey = (ticketId: string) => ['ticket', ticketId, 'analysis'] as const;

function ReviewForm({ analysis, categories }: { analysis: AnalysisDetail; categories?: Category[] }) {
  const cache = useQueryClient();
  const notify = useFeedback();
  const form = useForm<z.input<typeof schema>, unknown, z.output<typeof schema>>({ resolver: zodResolver(schema), defaultValues: { decision: '', corrected_category_id: '', corrected_priority: '', review_notes: '' } });
  const decision = useWatch({ control: form.control, name: 'decision' });
  const { errors, isSubmitting } = form.formState;
  const review = useMutation({ mutationFn: (input: ReviewInput) => api.review(analysis.id, input), onSuccess: (result) => {
    cache.setQueryData(analysisKey(analysis.ticket_id), { ...analysis, review: result });
    void cache.invalidateQueries({ queryKey: ticketQuery(analysis.ticket_id).queryKey });
    void cache.invalidateQueries({ queryKey: ['tickets'] });
    void cache.invalidateQueries({ queryKey: ['analyses'] });
    notify('Human review recorded.');
  } });
  return <form className="form-grid border-t border-border pt-4" noValidate onSubmit={form.handleSubmit(async (values) => {
    if (!values.decision) return;
    const input: ReviewInput = { decision: values.decision, review_notes: values.review_notes || null };
    if (values.decision === 'corrected') {
      input.corrected_category_id = values.corrected_category_id || null;
      input.corrected_priority = values.corrected_priority || null;
    }
    await review.mutateAsync(input).catch(() => undefined);
  })}>
    <div><h3 className="text-sm font-semibold">Human review</h3><p className="subtle">Approval or correction may update the ticket’s category and priority. Rejection records the decision only.</p></div>
    <Field id="review-decision" label="Decision" error={errors.decision?.message}>
      <select id="review-decision" aria-invalid={!!errors.decision} aria-describedby={errors.decision && 'review-decision-help'} {...form.register('decision')}>
        <option value="">Choose a decision</option>{Object.entries(decisionOptions).map(([value, label]) => <option key={value} value={value} disabled={value === 'approved' && !analysis.predicted_category_id && !analysis.predicted_priority}>{label}</option>)}
      </select>
    </Field>
    {decision === 'corrected' && <div className="form-columns">
      <Field id="corrected-category" label="Corrected category" error={errors.corrected_category_id?.message}>
        <select id="corrected-category" aria-invalid={!!errors.corrected_category_id} aria-describedby={errors.corrected_category_id && 'corrected-category-help'} {...form.register('corrected_category_id')}>
          <option value="">Keep suggestion</option>{categories?.map(({ id, name }) => <option key={id} value={id}>{name}</option>)}
        </select>
      </Field>
      <Field id="corrected-priority" label="Corrected priority"><select id="corrected-priority" {...form.register('corrected_priority')}><option value="">Keep suggestion</option>{priorities.map((priority) => <option key={priority}>{priority}</option>)}</select></Field>
    </div>}
    <Field id="review-notes" label="Review notes (optional)" error={errors.review_notes?.message}><textarea id="review-notes" dir="auto" rows={3} maxLength={5000} aria-invalid={!!errors.review_notes} aria-describedby={errors.review_notes && 'review-notes-help'} {...form.register('review_notes')} /></Field>
    <ErrorNotice error={review.error} />
    {review.error instanceof ApiError && review.error.status === 409 && <Refresh onClick={() => void cache.invalidateQueries({ queryKey: analysisKey(analysis.ticket_id) })} />}
    <div className="form-actions"><Button type="submit" disabled={isSubmitting}>{isSubmitting ? 'Recording…' : 'Record review'}</Button></div>
  </form>;
}

function AnalysisResult({ analysis, ticket, categories, waiting }: { analysis: AnalysisDetail; ticket: Ticket; categories?: Category[]; waiting: boolean }) {
  const extracted = analysis.extracted_data;
  const suggested = extracted?.suggested_resolution;
  const unlistedCategory = typeof extracted?.category === 'string' ? extracted.category : null;
  const flags = Array.isArray(extracted?.safety_flags) && extracted.safety_flags.length > 0;
  const errors = Array.isArray(extracted?.errors) && extracted.errors.length > 0;
  return <>
    <dl className="detail-facts">
      <div><dt>Suggested category</dt><dd>{lookup(categories, analysis.predicted_category_id, unlistedCategory ?? '—')}</dd></div>
      <div><dt>Suggested priority</dt><dd><Badge value={analysis.predicted_priority} /></dd></div>
      <div><dt>Confidence</dt><dd>{analysis.confidence_score == null ? '—' : new Intl.NumberFormat('en', { style: 'percent', maximumFractionDigits: 0 }).format(analysis.confidence_score)}</dd></div>
      <div><dt>Analysis recorded</dt><dd>{formatDate(analysis.created_at)}</dd></div>
      {analysis.model_name && <div><dt>Model</dt><dd>{analysis.model_name}</dd></div>}
    </dl>
    {errors && <p className="inline-warning">Analysis was incomplete. Verify the result and triage the ticket manually if needed.</p>}
    {flags && <p className="inline-warning">Automated checks flagged this suggestion. Review it carefully before applying any recommendation.</p>}
    {unlistedCategory && extracted?.category_matched === false && <p className="subtle">The suggested category is not in the directory. Select the appropriate category when reviewing.</p>}
    {analysis.reasoning && <div><h3 className="text-sm font-semibold">Reasoning</h3><p className="wrap-text text-sm" dir="auto">{analysis.reasoning}</p></div>}
    {typeof suggested === 'string' && suggested && <div><h3 className="text-sm font-semibold">Suggested resolution</h3><p className="wrap-text text-sm" dir="auto">{suggested}</p></div>}
    {analysis.review ? <div className="inline-info stack">
      <p className="flex flex-wrap items-center gap-2"><strong>Review recorded</strong><Badge value={analysis.review.decision} /><time dateTime={analysis.review.reviewed_at}>{formatDate(analysis.review.reviewed_at)}</time></p>
      {analysis.review.corrected_category_id && <p>Corrected category: {lookup(categories, analysis.review.corrected_category_id)}</p>}
      {analysis.review.corrected_priority && <p>Corrected priority: {analysis.review.corrected_priority}</p>}
      {analysis.review.review_notes && <p className="wrap-text" dir="auto">{analysis.review.review_notes}</p>}
      {analysis.review.reviewer_id && <p className="wrap-text">Reviewer ID: <bdi className="mono">{analysis.review.reviewer_id}</bdi></p>}
    </div> : ticket.status !== 'Closed' && !waiting && <ReviewForm key={analysis.id} analysis={analysis} categories={categories} />}
  </>;
}

const pollingWindow = 120_000;

export function AnalysisPanel({ ticket, categories }: { ticket: Ticket; categories?: Category[] }) {
  const cache = useQueryClient();
  const notify = useFeedback();
  const [queued, setQueued] = useState<{ baseline?: string; deadline: number } | null>(null);
  const [timedOut, setTimedOut] = useState(false);
  const query = useQuery({
    queryKey: analysisKey(ticket.id), queryFn: ({ signal }) => api.analysis(ticket.id, signal),
    refetchInterval: (state) => queued && Date.now() < queued.deadline && state.state.data?.id === queued.baseline ? 4000 : false,
  });
  const sameAnalysis = !!queued && query.data?.id === queued.baseline;
  const waiting = sameAnalysis && !timedOut;
  useEffect(() => {
    if (!waiting || !queued) return;
    const timer = window.setTimeout(() => setTimedOut(true), Math.max(0, queued.deadline - Date.now()));
    return () => window.clearTimeout(timer);
  }, [waiting, queued]);
  useEffect(() => {
    if (queued && query.data && query.data.id !== queued.baseline) {
      void cache.invalidateQueries({ queryKey: ['ticket', ticket.id, 'activity'] });
      void cache.invalidateQueries({ queryKey: ['analyses'] });
    }
  }, [cache, queued, query.data, ticket.id]);
  const generate = useMutation<Awaited<ReturnType<typeof api.queueAnalysis>>, Error, string | undefined>({ mutationFn: () => api.queueAnalysis(ticket.id), onSuccess: (_, baseline) => {
    setTimedOut(false);
    setQueued({ baseline, deadline: Date.now() + pollingWindow });
    notify('Analysis request accepted.');
    void cache.invalidateQueries({ queryKey: analysisKey(ticket.id) });
    void cache.invalidateQueries({ queryKey: ['analyses'] });
  } });

  return <div id="ai-analysis"><Section title="AI analysis" description="Advisory triage. A human must review the result." action={<Refresh onClick={() => void query.refetch()} busy={query.isFetching} />}>
    {query.isPending ? <Loading label="Loading analysis…" /> : query.isError ? <div className="section-body"><ErrorNotice error={query.error} retry={() => void query.refetch()} /></div> : <div className="section-body stack">
      {waiting && <p className="inline-info" role="status">Analysis requested. Checking for a new result…</p>}
      {sameAnalysis && timedOut && <p className="inline-info" role="status">No new analysis is available yet. Refresh later to check for a result.</p>}
      {query.data ? <AnalysisResult analysis={query.data} ticket={ticket} categories={categories} waiting={waiting} /> : !waiting && <Empty title="No analysis available yet" description="New tickets may be analyzed automatically. You can refresh or request a new run when available." />}
      <ErrorNotice error={generate.error} />
      {ticket.status !== 'Closed' && <Button className="justify-self-start" variant="outline" disabled={waiting || generate.isPending} onClick={() => generate.mutate(query.data?.id)}><Sparkles size={16} /> {generate.isPending ? 'Requesting…' : query.data ? 'Run analysis again' : 'Request analysis'}</Button>}
    </div>}
  </Section></div>;
}
