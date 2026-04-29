"use client";

import { useState } from "react";
import { Plus, Tag as TagIcon, X } from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import {
  useDiseaseTagsForPicker,
} from "@/lib/hooks/use-disease-tags";
import {
  usePatientTags,
  useTagPatient,
  useUntagPatient,
} from "@/lib/hooks/use-patient-tags";
import type { TagConfidence } from "@/lib/types";

interface TagManagerProps {
  patientId: number;
}

export function TagManager({ patientId }: TagManagerProps) {
  const { data: applied, isLoading: appliedLoading } = usePatientTags(patientId);
  const tagPatient = useTagPatient(patientId);
  const untagPatient = useUntagPatient(patientId);

  const [dialogOpen, setDialogOpen] = useState(false);

  const handleRemove = (patientTagId: number, label: string) => {
    untagPatient.mutate(patientTagId, {
      onSuccess: () => toast.success(`Removed "${label}"`),
      onError: () => toast.error("Failed to remove tag"),
    });
  };

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-3">
        <div className="flex items-center gap-2">
          <TagIcon className="h-4 w-4 text-primary" />
          <CardTitle className="font-heading text-lg">Disease Tags</CardTitle>
        </div>
        <Button size="sm" variant="outline" onClick={() => setDialogOpen(true)}>
          <Plus className="mr-1.5 h-4 w-4" />
          Add Tag
        </Button>
      </CardHeader>
      <CardContent>
        {appliedLoading ? (
          <div className="flex flex-wrap gap-2">
            <Skeleton className="h-6 w-24" />
            <Skeleton className="h-6 w-32" />
          </div>
        ) : applied && applied.length > 0 ? (
          <div className="flex flex-wrap gap-2">
            {applied.map((pt) => (
              <Badge
                key={pt.id}
                variant="secondary"
                className="gap-1.5 py-1 pl-2.5 pr-1"
              >
                <span className="text-xs font-medium">
                  {pt.tag_display_name ?? pt.tag_slug}
                </span>
                {pt.confidence === "suspected" && (
                  <span className="text-[10px] uppercase tracking-wide text-muted-foreground">
                    suspected
                  </span>
                )}
                <button
                  type="button"
                  className="ml-1 rounded-full p-0.5 transition hover:bg-muted-foreground/20"
                  aria-label={`Remove ${pt.tag_display_name}`}
                  onClick={() =>
                    handleRemove(pt.id, pt.tag_display_name ?? pt.tag_slug ?? "tag")
                  }
                  disabled={untagPatient.isPending}
                >
                  <X className="h-3 w-3" />
                </button>
              </Badge>
            ))}
          </div>
        ) : (
          <p className="text-sm text-muted-foreground">
            No disease tags applied yet. Tags help group patients into cohorts for
            federated learning.
          </p>
        )}
      </CardContent>

      <AddTagDialog
        open={dialogOpen}
        onOpenChange={setDialogOpen}
        appliedDiseaseTagIds={(applied ?? []).map((pt) => pt.disease_tag_id)}
        onSubmit={(payload, tagDisplayName) => {
          tagPatient.mutate(payload, {
            onSuccess: () => {
              toast.success(`Added "${tagDisplayName}"`);
              setDialogOpen(false);
            },
            onError: (err: unknown) => {
              const message =
                (err as { response?: { data?: { message?: string } } })?.response
                  ?.data?.message ?? "Failed to add tag";
              toast.error(message);
            },
          });
        }}
        isSubmitting={tagPatient.isPending}
      />
    </Card>
  );
}

interface AddTagDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  appliedDiseaseTagIds: number[];
  onSubmit: (
    payload: { disease_tag_id: number; confidence: TagConfidence; notes?: string },
    tagDisplayName: string,
  ) => void;
  isSubmitting: boolean;
}

function AddTagDialog({
  open,
  onOpenChange,
  appliedDiseaseTagIds,
  onSubmit,
  isSubmitting,
}: AddTagDialogProps) {
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState<string>("");
  const [confidence, setConfidence] = useState<TagConfidence>("confirmed");
  const [notes, setNotes] = useState("");

  const { data: tags, isLoading } = useDiseaseTagsForPicker({ q: search });

  const available = (tags?.items ?? []).filter(
    (t) => !appliedDiseaseTagIds.includes(t.id),
  );

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected) return;
    const tag = available.find((t) => String(t.id) === selected);
    onSubmit(
      {
        disease_tag_id: Number(selected),
        confidence,
        notes: notes.trim() ? notes.trim() : undefined,
      },
      tag?.display_name ?? "tag",
    );
  };

  const handleOpenChange = (next: boolean) => {
    onOpenChange(next);
    if (!next) {
      setSearch("");
      setSelected("");
      setConfidence("confirmed");
      setNotes("");
    }
  };

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="sm:max-w-md">
        <form onSubmit={handleSubmit}>
          <DialogHeader>
            <DialogTitle>Add Disease Tag</DialogTitle>
            <DialogDescription>
              Tag this patient with a disease or condition. Tags feed cohorts used
              for federated model training.
            </DialogDescription>
          </DialogHeader>

          <div className="grid gap-4 py-4">
            <div className="grid gap-2">
              <Label htmlFor="tag-search">Search</Label>
              <Input
                id="tag-search"
                placeholder="Filter tags…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                autoComplete="off"
              />
            </div>

            <div className="grid gap-2">
              <Label htmlFor="tag-select">Tag</Label>
              <Select value={selected} onValueChange={setSelected}>
                <SelectTrigger id="tag-select">
                  <SelectValue placeholder={isLoading ? "Loading…" : "Pick a tag"} />
                </SelectTrigger>
                <SelectContent className="max-h-72">
                  {available.length === 0 && !isLoading ? (
                    <div className="px-3 py-2 text-sm text-muted-foreground">
                      No matching tags.
                    </div>
                  ) : (
                    available.map((t) => (
                      <SelectItem key={t.id} value={String(t.id)}>
                        <div className="flex flex-col">
                          <span className="text-sm font-medium">
                            {t.display_name}
                          </span>
                          <span className="text-[11px] text-muted-foreground">
                            {t.slug}
                            {t.category ? ` · ${t.category}` : ""}
                          </span>
                        </div>
                      </SelectItem>
                    ))
                  )}
                </SelectContent>
              </Select>
            </div>

            <div className="grid gap-2">
              <Label htmlFor="confidence">Confidence</Label>
              <Select
                value={confidence}
                onValueChange={(v) => setConfidence(v as TagConfidence)}
              >
                <SelectTrigger id="confidence">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="confirmed">Confirmed</SelectItem>
                  <SelectItem value="suspected">Suspected</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="grid gap-2">
              <Label htmlFor="notes">Notes (optional)</Label>
              <Textarea
                id="notes"
                placeholder="Clinical note, lab values, etc."
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                rows={3}
              />
            </div>
          </div>

          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={() => handleOpenChange(false)}
              disabled={isSubmitting}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={!selected || isSubmitting}>
              {isSubmitting ? "Adding…" : "Add Tag"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
