"use client";

import { useMemo, useState } from "react";
import { Plus, Tags as TagsIcon, Pencil, Power, Search } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { StatusBadge } from "@/components/shared/status-badge";
import { PageHeader } from "@/components/shared/page-header";
import { EmptyState } from "@/components/shared/empty-state";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Textarea } from "@/components/ui/textarea";
import {
  useCreateDiseaseTag,
  useDeactivateDiseaseTag,
  useDiseaseTags,
  useUpdateDiseaseTag,
} from "@/lib/hooks/use-disease-tags";
import type { DiseaseTag } from "@/lib/types";

export default function SuperAdminDiseaseTagsPage() {
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState<DiseaseTag | null>(null);
  const [createOpen, setCreateOpen] = useState(false);

  const { data, isLoading } = useDiseaseTags({
    q: search || undefined,
    page,
    per_page: 20,
  });
  const tags = data?.items ?? [];
  const totalPages = data?.pages ?? 1;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Disease Tags"
        description="Controlled vocabulary used for federated cohort training"
      >
        <Dialog open={createOpen} onOpenChange={setCreateOpen}>
          <DialogTrigger asChild>
            <Button>
              <Plus className="mr-2 h-4 w-4" />
              New Tag
            </Button>
          </DialogTrigger>
          <CreateOrEditDialogContent
            mode="create"
            onClose={() => setCreateOpen(false)}
          />
        </Dialog>
      </PageHeader>

      <div className="relative max-w-sm">
        <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
        <Input
          className="pl-9"
          placeholder="Search by slug or name…"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            setPage(1);
          }}
        />
      </div>

      <Card>
        <CardContent className="p-0">
          {isLoading ? (
            <div className="space-y-3 p-6">
              {Array.from({ length: 5 }).map((_, i) => (
                <Skeleton key={i} className="h-10 w-full" />
              ))}
            </div>
          ) : tags.length === 0 ? (
            <EmptyState
              icon={TagsIcon}
              title="No disease tags yet"
              description="Create your first tag to start grouping patients into cohorts."
            />
          ) : (
            <>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Slug</TableHead>
                    <TableHead>Display Name</TableHead>
                    <TableHead>Category</TableHead>
                    <TableHead>ICD-10</TableHead>
                    <TableHead className="text-right">Patients</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead className="w-32 text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {tags.map((t) => (
                    <TableRow key={t.id}>
                      <TableCell className="font-mono text-xs">{t.slug}</TableCell>
                      <TableCell className="font-medium">{t.display_name}</TableCell>
                      <TableCell className="text-muted-foreground">
                        {t.category ?? "—"}
                      </TableCell>
                      <TableCell className="font-mono text-xs">
                        {t.icd10_hint ?? "—"}
                      </TableCell>
                      <TableCell className="text-right font-mono text-sm">
                        {t.patient_count ?? 0}
                      </TableCell>
                      <TableCell>
                        <StatusBadge
                          status={t.is_active ? "active" : "cancelled"}
                        />
                      </TableCell>
                      <TableCell className="text-right">
                        <Button
                          size="icon"
                          variant="ghost"
                          aria-label="Edit"
                          onClick={() => setEditing(t)}
                        >
                          <Pencil className="h-4 w-4" />
                        </Button>
                        <DeactivateButton tag={t} />
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>

              {totalPages > 1 && (
                <div className="flex items-center justify-between border-t px-6 py-4">
                  <p className="text-sm text-muted-foreground">
                    Page {page} of {totalPages} ({data?.total ?? 0} tags)
                  </p>
                  <div className="flex gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={page <= 1}
                      onClick={() => setPage((p) => p - 1)}
                    >
                      Previous
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={page >= totalPages}
                      onClick={() => setPage((p) => p + 1)}
                    >
                      Next
                    </Button>
                  </div>
                </div>
              )}
            </>
          )}
        </CardContent>
      </Card>

      <Dialog
        open={!!editing}
        onOpenChange={(open) => {
          if (!open) setEditing(null);
        }}
      >
        {editing ? (
          <CreateOrEditDialogContent
            mode="edit"
            tag={editing}
            onClose={() => setEditing(null)}
          />
        ) : null}
      </Dialog>
    </div>
  );
}

function DeactivateButton({ tag }: { tag: DiseaseTag }) {
  const deactivate = useDeactivateDiseaseTag();
  const update = useUpdateDiseaseTag();

  if (tag.is_active) {
    return (
      <Button
        size="icon"
        variant="ghost"
        aria-label="Deactivate"
        disabled={deactivate.isPending}
        onClick={() =>
          deactivate.mutate(tag.id, {
            onSuccess: () => toast.success(`Deactivated "${tag.display_name}"`),
            onError: () => toast.error("Failed to deactivate tag"),
          })
        }
      >
        <Power className="h-4 w-4" />
      </Button>
    );
  }
  return (
    <Button
      size="icon"
      variant="ghost"
      aria-label="Reactivate"
      disabled={update.isPending}
      onClick={() =>
        update.mutate(
          { id: tag.id, data: { is_active: true } },
          {
            onSuccess: () => toast.success(`Reactivated "${tag.display_name}"`),
            onError: () => toast.error("Failed to reactivate tag"),
          },
        )
      }
    >
      <Power className="h-4 w-4 text-emerald-500" />
    </Button>
  );
}

interface CreateOrEditProps {
  mode: "create" | "edit";
  tag?: DiseaseTag;
  onClose: () => void;
}

function CreateOrEditDialogContent({ mode, tag, onClose }: CreateOrEditProps) {
  const create = useCreateDiseaseTag();
  const update = useUpdateDiseaseTag();
  const isEdit = mode === "edit";
  const isPending = create.isPending || update.isPending;

  const initial = useMemo(
    () => ({
      slug: tag?.slug ?? "",
      display_name: tag?.display_name ?? "",
      category: tag?.category ?? "",
      icd10_hint: tag?.icd10_hint ?? "",
      description: tag?.description ?? "",
    }),
    [tag],
  );
  const [form, setForm] = useState(initial);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (isEdit && tag) {
      update.mutate(
        {
          id: tag.id,
          data: {
            display_name: form.display_name,
            category: form.category || undefined,
            icd10_hint: form.icd10_hint || undefined,
            description: form.description || undefined,
          },
        },
        {
          onSuccess: () => {
            toast.success("Tag updated");
            onClose();
          },
          onError: () => toast.error("Failed to update tag"),
        },
      );
    } else {
      create.mutate(
        {
          slug: form.slug.trim(),
          display_name: form.display_name.trim(),
          category: form.category.trim() || undefined,
          icd10_hint: form.icd10_hint.trim() || undefined,
          description: form.description.trim() || undefined,
        },
        {
          onSuccess: () => {
            toast.success("Tag created");
            onClose();
          },
          onError: (err: unknown) => {
            const message =
              (err as { response?: { data?: { message?: string } } })?.response
                ?.data?.message ?? "Failed to create tag";
            toast.error(message);
          },
        },
      );
    }
  };

  return (
    <DialogContent className="sm:max-w-md">
      <form onSubmit={handleSubmit} className="space-y-4">
        <DialogHeader>
          <DialogTitle>{isEdit ? "Edit Tag" : "New Disease Tag"}</DialogTitle>
          <DialogDescription>
            {isEdit
              ? "Update the display, category, or notes."
              : "Add a tag to the global vocabulary. Slug is permanent."}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-2">
          <Label htmlFor="slug">Slug</Label>
          <Input
            id="slug"
            placeholder="diabetes_t2"
            value={form.slug}
            onChange={(e) => setForm({ ...form, slug: e.target.value })}
            disabled={isEdit}
            required
          />
          <p className="text-xs text-muted-foreground">
            Lowercase letters, digits, and underscores only.
          </p>
        </div>

        <div className="space-y-2">
          <Label htmlFor="display_name">Display Name</Label>
          <Input
            id="display_name"
            placeholder="Type 2 Diabetes"
            value={form.display_name}
            onChange={(e) => setForm({ ...form, display_name: e.target.value })}
            required
          />
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div className="space-y-2">
            <Label htmlFor="category">Category</Label>
            <Input
              id="category"
              placeholder="metabolic"
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="icd10_hint">ICD-10 Hint</Label>
            <Input
              id="icd10_hint"
              placeholder="E11"
              value={form.icd10_hint}
              onChange={(e) => setForm({ ...form, icd10_hint: e.target.value })}
            />
          </div>
        </div>

        <div className="space-y-2">
          <Label htmlFor="description">Description</Label>
          <Textarea
            id="description"
            placeholder="Optional. Clinical description, scope, inclusion criteria…"
            rows={3}
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
          />
        </div>

        <DialogFooter>
          <Button type="button" variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={isPending}>
            {isPending
              ? isEdit
                ? "Saving…"
                : "Creating…"
              : isEdit
                ? "Save"
                : "Create Tag"}
          </Button>
        </DialogFooter>
      </form>
    </DialogContent>
  );
}
