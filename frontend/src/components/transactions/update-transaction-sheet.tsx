"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import { formatCurrency } from "@/lib/currency";
import { useAllCategoryGroups } from "@/hooks/use-categories";
import { useAllAccounts } from "@/hooks/use-accounts";
import { useUpdateTransaction } from "@/hooks/use-transactions";
import { useRecurrentTransactions, useCreateRecurrent } from "@/hooks/use-recurrent";
import {
  useDeleteAttachment,
  useDownloadAttachment,
  useTransactionAttachments,
  useUploadAttachment,
} from "@/hooks/use-transaction-attachments";
import { AttachmentList } from "@/components/transactions/attachment-list";
import { AttachmentUploader } from "@/components/transactions/attachment-uploader";
import type { Transaction, RecurrentTransaction, TransactionAttachment } from "@/types";

const MAX_ATTACHMENTS_PER_TRANSACTION = 5;

interface UpdateTransactionSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  transaction: Transaction | null;
  /**
   * When `true`, all inputs are disabled, the recurrence link controls are
   * hidden, and the Save button is replaced with Close. Pages should pass
   * `readOnly={!canUpdateTransaction}` so users without update permission can
   * still inspect the record without walking into a 403.
   */
  readOnly?: boolean;
}

interface FormErrors {
  amount?: string;
  payee?: string;
  date?: string;
  account?: string;
}

type SheetView = "edit" | "recurrence-options" | "create-recurrent";

function showSuccessToast(title: string, subtitle: string) {
  toast.custom(() => (
    <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-[#4edea3]">
      <div className="w-10 h-10 bg-tertiary-fixed rounded-lg flex items-center justify-center shrink-0">
        <span className="material-symbols-outlined text-on-tertiary-fixed font-bold">check</span>
      </div>
      <div className="flex flex-col">
        <p className="text-on-surface font-bold text-sm tracking-tight">{title}</p>
        <p className="text-on-surface-variant text-xs font-medium">{subtitle}</p>
      </div>
    </div>
  ), { position: "bottom-left", duration: 4000 });
}

function showErrorToast(title: string, message: string) {
  toast.custom(() => (
    <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-error">
      <div className="w-10 h-10 bg-error-container rounded-lg flex items-center justify-center shrink-0">
        <span className="material-symbols-outlined text-on-error-container font-bold">error</span>
      </div>
      <div className="flex flex-col">
        <p className="text-on-surface font-bold text-sm tracking-tight">{title}</p>
        <p className="text-on-surface-variant text-xs font-medium">{message}</p>
      </div>
    </div>
  ), { position: "bottom-left", duration: 4000 });
}

/* ─── Recurrence Options View ─── */
function RecurrenceOptionsView({
  onBack,
  onCreateNew,
  onClose,
  onLink,
  recurrentItems,
  takenIds,
}: {
  onBack: () => void;
  onCreateNew: () => void;
  onClose: () => void;
  onLink: (recurrentId: number) => void;
  recurrentItems: RecurrentTransaction[];
  takenIds: Set<number>;
}) {
  const { t } = useTranslation();
  const [search, setSearch] = useState("");

  const filtered = recurrentItems.filter((rt) =>
    rt.merchant.toLowerCase().includes(search.toLowerCase())
  );

  function handleLink(rt: RecurrentTransaction) {
    onLink(rt.id);
    showSuccessToast(t("transactions.editSheet.linked"), `${rt.merchant}`);
  }

  return (
    <>
      {/* Header */}
      <div className="p-8 pb-4 space-y-4">
        <div className="flex justify-between items-center">
          <button
            onClick={onBack}
            className="flex items-center gap-2 text-on-surface-variant hover:text-on-surface transition-colors"
          >
            <span className="material-symbols-outlined text-lg">arrow_back</span>
            <span className="text-xs font-semibold uppercase tracking-widest">{t("transactions.editSheet.backToDetails")}</span>
          </button>
          <button
            onClick={onClose}
            className="w-10 h-10 rounded-full hover:bg-surface-container-low transition-colors flex items-center justify-center"
          >
            <span className="material-symbols-outlined text-on-surface-variant">close</span>
          </button>
        </div>
        <h2 className="text-2xl font-light tracking-tight text-on-surface">{t("transactions.editSheet.recurrenceOptions")}</h2>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-8 pt-4 space-y-8">
        {/* Info Card */}
        <div className="bg-surface-container-low p-5 rounded-lg border border-outline-variant/15">
          <p className="text-sm text-on-surface-variant leading-relaxed">
            {t("transactions.editSheet.recurrenceDescription")}
          </p>
        </div>

        <div className="space-y-6">
          {/* Create New */}
          <div className="space-y-3">
            <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">
              {t("transactions.editSheet.newPlan")}
            </label>
            <button
              onClick={onCreateNew}
              className="w-full py-5 bg-surface-container-high text-on-surface font-medium rounded-xl hover:bg-surface-container transition-all flex items-center justify-center gap-3 border border-outline-variant/30 group"
            >
              <span className="material-symbols-outlined text-primary-container transition-transform group-hover:scale-110">
                add_circle
              </span>
              {t("transactions.editSheet.createNewRecurring")}
            </button>
          </div>

          {/* Link Existing */}
          <div className="space-y-3">
            <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">
              {t("transactions.editSheet.linkToExisting")}
            </label>
            <div className="relative mb-3">
              <span className="material-symbols-outlined absolute left-4 top-1/2 -translate-y-1/2 text-on-surface-variant text-lg">
                search
              </span>
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="w-full bg-surface-container-low border-none rounded-lg py-3 pl-12 pr-10 text-on-surface focus:ring-2 focus:ring-primary-container/10 transition-shadow placeholder:text-surface-dim text-sm outline-none"
                placeholder={t("transactions.editSheet.searchPlans")}
                type="text"
              />
            </div>
            <div className="bg-surface-container-low rounded-xl overflow-hidden border border-outline-variant/15">
              {filtered.length === 0 ? (
                <div className="p-6 text-center text-sm text-on-surface-variant">
                  {t("transactions.editSheet.noPlansFound")}
                </div>
              ) : (
                filtered.map((rt, i) => {
                  const taken = takenIds.has(rt.id);
                  return (
                    <div
                      key={rt.id}
                      onClick={() => !taken && handleLink(rt)}
                      className={cn(
                        "p-4 flex justify-between items-center transition-colors",
                        i < filtered.length - 1 && "border-b border-outline-variant/10",
                        taken ? "opacity-40 cursor-not-allowed" : "hover:bg-surface-container-high cursor-pointer"
                      )}
                    >
                      <div className="flex flex-col">
                        <span className="text-on-surface font-medium text-sm">{rt.merchant}</span>
                        <span className="text-[10px] text-on-surface-variant uppercase tracking-tight">
                          {t("transactions.editSheet.every")} {rt.cadence} &bull; {t("transactions.editSheet.due")}: {rt.cycles[0]?.billingDate ?? rt.anchorDate}
                        </span>
                        {taken && (
                          <span className="text-[10px] text-error font-medium mt-0.5">{t("transactions.editSheet.alreadyLinked")}</span>
                        )}
                      </div>
                      <span className="text-on-surface font-semibold text-sm">
                        {formatCurrency(rt.amount)}
                      </span>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Footer */}
      <div className="p-8 border-t border-outline-variant/15 glass-nav flex flex-col gap-3">
        <button
          onClick={onBack}
          className="w-full py-4 bg-secondary-container text-on-secondary-container font-medium rounded-lg hover:bg-surface-container-high transition-all"
        >
          {t("common.cancel")}
        </button>
      </div>
    </>
  );
}

/* ─── Create New Recurrent View ─── */
interface RecurrentErrors {
  merchant?: string;
  anchorDate?: string;
  startDate?: string;
  endDate?: string;
}

function CreateRecurrentView({
  onBack,
  onClose,
  onLink,
  transaction,
  allCategories,
  allAccounts,
}: {
  onBack: () => void;
  onClose: () => void;
  onLink: (recurrentId: number) => void;
  transaction: Transaction;
  allCategories: { id: number; name: string }[];
  allAccounts: { id: number; name: string }[];
}) {
  const { t } = useTranslation();
  const createRecurrent = useCreateRecurrent();
  const [merchant, setMerchant] = useState(transaction.payee);
  const [cadence, setCadence] = useState("Monthly");
  const [anchorDate, setAnchorDate] = useState(transaction.date);
  const [category, setCategory] = useState(transaction.categoryId ? String(transaction.categoryId) : "");
  const [account, setAccount] = useState(transaction.accountId ? String(transaction.accountId) : "");
  const [startDate, setStartDate] = useState(transaction.date);
  const [endDate, setEndDate] = useState("");
  const [notes, setNotes] = useState(transaction.notes);
  const [errors, setErrors] = useState<RecurrentErrors>({});

  function clearError(field: keyof RecurrentErrors) {
    setErrors((prev) => ({ ...prev, [field]: undefined }));
  }

  function validate(): boolean {
    const newErrors: RecurrentErrors = {};

    if (!merchant.trim()) {
      newErrors.merchant = t("transactions.addSheet.payeeRequired");
    }
    if (!anchorDate) {
      newErrors.anchorDate = t("transactions.addSheet.dateRequired");
    }
    if (!startDate) {
      newErrors.startDate = t("transactions.addSheet.dateRequired");
    }
    if (endDate && startDate && endDate < startDate) {
      newErrors.endDate = t("transactions.addSheet.dateRequired");
    }

    setErrors(newErrors);

    if (Object.keys(newErrors).length > 0) {
      showErrorToast(t("common.validationError"), Object.values(newErrors)[0]!);
      return false;
    }
    return true;
  }

  function handleSave() {
    if (!validate()) return;
    const payload: Record<string, unknown> = {
      merchant: merchant.trim(),
      cadence: cadence.toLowerCase(),
      anchor_date: anchorDate,
      expected_amount: Math.abs(transaction.amount),
      category_id: category ? Number(category) : undefined,
      account_id: account ? Number(account) : undefined,
      start_date: startDate,
      end_date: endDate || undefined,
      notes: notes.trim(),
    };
    createRecurrent.mutate(payload, {
      onSuccess: (data) => {
        onLink(data.id);
        showSuccessToast(t("transactions.editSheet.recurrentCreated"), `${merchant} — ${cadence}`);
      },
      onError: () => showErrorToast(t("transactions.editSheet.recurrentCreateFailed"), t("transactions.editSheet.recurrentCreateFailed")),
    });
  }

  const inputBase = "w-full bg-surface-container-low border-none rounded-lg p-4 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10 outline-none";
  const inputError = "ring-2 ring-error/30";

  return (
    <>
      {/* Header */}
      <div className="p-8 pb-4 space-y-4">
        <div className="flex justify-between items-center">
          <button
            onClick={onBack}
            className="flex items-center gap-2 text-on-surface-variant hover:text-on-surface transition-colors"
          >
            <span className="material-symbols-outlined text-lg">arrow_back</span>
            <span className="text-xs font-semibold uppercase tracking-widest">{t("transactions.editSheet.backToOptions")}</span>
          </button>
          <button
            onClick={onClose}
            className="w-10 h-10 rounded-full hover:bg-surface-container-low transition-colors flex items-center justify-center"
          >
            <span className="material-symbols-outlined text-on-surface-variant">close</span>
          </button>
        </div>
        <div>
          <h2 className="text-2xl font-bold tracking-tight text-on-surface">{t("transactions.editSheet.newRecurrentTransaction")}</h2>
          <p className="text-sm text-on-surface-variant mt-1">{t("transactions.editSheet.configureEntry")}</p>
        </div>
      </div>

      {/* Form */}
      <div className="flex-1 overflow-y-auto p-8 pt-4 space-y-8">
        {/* Merchant */}
        <div className="space-y-2">
          <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">{t("recurrent.sheet.merchantName")}</label>
          <input
            value={merchant}
            onChange={(e) => { setMerchant(e.target.value); clearError("merchant"); }}
            className={cn(inputBase, errors.merchant && inputError)}
            placeholder={t("recurrent.sheet.merchantPlaceholder")}
            type="text"
          />
          {errors.merchant && <p className="text-xs font-medium text-error">{errors.merchant}</p>}
        </div>

        {/* Cadence & Initial Date */}
        <div className="grid grid-cols-2 gap-4">
          <div className="space-y-2">
            <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">{t("recurrent.sheet.repeatingCadence")}</label>
            <select
              value={cadence}
              onChange={(e) => setCadence(e.target.value)}
              className={cn(inputBase, "appearance-none")}
            >
              <option value="Weekly">{t("common.weekly")}</option>
              <option value="Monthly">{t("common.monthly")}</option>
              <option value="Quarterly">{t("common.quarterly")}</option>
              <option value="Yearly">{t("common.yearly")}</option>
            </select>
          </div>
          <div className="space-y-2">
            <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">{t("recurrent.sheet.anchorDate")}</label>
            <input
              value={anchorDate}
              onChange={(e) => { setAnchorDate(e.target.value); clearError("anchorDate"); }}
              className={cn(inputBase, errors.anchorDate && inputError)}
              type="date"
            />
            {errors.anchorDate && <p className="text-xs font-medium text-error">{errors.anchorDate}</p>}
          </div>
        </div>

        {/* Category & Account */}
        <div className="grid grid-cols-2 gap-4">
          <div className="space-y-2">
            <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">{t("common.category")}</label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className={cn(inputBase, "appearance-none")}
            >
              {allCategories.map((c) => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </select>
          </div>
          <div className="space-y-2">
            <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">{t("recurrent.sheet.paidFrom")}</label>
            <select
              value={account}
              onChange={(e) => setAccount(e.target.value)}
              className={cn(inputBase, "appearance-none")}
            >
              {allAccounts.map((a) => (
                <option key={a.id} value={a.id}>{a.name}</option>
              ))}
            </select>
          </div>
        </div>

        {/* Duration */}
        <div className="space-y-2">
          <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">{t("recurrent.sheet.duration")}</label>
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1">
              <input
                value={startDate}
                onChange={(e) => { setStartDate(e.target.value); clearError("startDate"); }}
                className={cn(inputBase, errors.startDate && inputError)}
                placeholder={t("recurrent.sheet.startDate")}
                type="date"
              />
              {errors.startDate && <p className="text-xs font-medium text-error">{errors.startDate}</p>}
            </div>
            <div className="space-y-1">
              <input
                value={endDate}
                onChange={(e) => { setEndDate(e.target.value); clearError("endDate"); }}
                className={cn(inputBase, errors.endDate && inputError)}
                placeholder={t("recurrent.sheet.endDateOptional")}
                type="date"
              />
              {errors.endDate && <p className="text-xs font-medium text-error">{errors.endDate}</p>}
            </div>
          </div>
        </div>

        {/* Notes */}
        <div className="space-y-2">
          <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">{t("common.notes")}</label>
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            className={cn(inputBase, "resize-none")}
            placeholder={t("recurrent.sheet.notesPlaceholder")}
            rows={3}
          />
        </div>
      </div>

      {/* Footer */}
      <div className="p-8 border-t border-outline-variant/15 glass-nav flex items-center gap-4">
        <button
          onClick={handleSave}
          className="flex-1 py-4 bg-primary-container text-on-primary font-medium rounded-lg hover:shadow-lg transition-all flex items-center justify-center gap-2"
        >
          <span className="material-symbols-outlined text-sm">save</span>
          {t("transactions.addSheet.saveTransaction")}
        </button>
        <button
          onClick={onBack}
          className="px-6 py-4 bg-secondary-container text-on-secondary-container font-medium rounded-lg hover:bg-surface-container-high transition-all"
        >
          {t("common.cancel")}
        </button>
      </div>
    </>
  );
}

/* ─── Main Update Transaction Sheet ─── */
export function UpdateTransactionSheet({ open, onOpenChange, transaction, readOnly = false }: UpdateTransactionSheetProps) {
  const { t } = useTranslation();
  // Sheet only opens against an existing transaction, so readOnly always
  // applies when set — there is no "create" mode here.
  const isReadOnly = readOnly;
  const { data: categoryGroups = [] } = useAllCategoryGroups();
  const { data: accountsList = [] } = useAllAccounts();
  const { data: recurrentData } = useRecurrentTransactions({
    page: -1,
    cycle_date: transaction?.date,
  });
  const updateTransaction = useUpdateTransaction();

  const attachmentsQuery = useTransactionAttachments(transaction?.id ?? null);
  const uploadAttachment = useUploadAttachment();
  const deleteAttachment = useDeleteAttachment();
  const downloadAttachment = useDownloadAttachment();
  const attachments: TransactionAttachment[] = attachmentsQuery.data ?? [];
  const remainingAttachmentSlots =
    MAX_ATTACHMENTS_PER_TRANSACTION - attachments.length;

  async function handleAttachmentUpload(files: File[]) {
    if (!transaction) return;
    for (const file of files) {
      try {
        await uploadAttachment.mutateAsync({
          transactionId: transaction.id,
          file,
        });
      } catch (err) {
        const raw = (err as { body?: { detail?: unknown } })?.body?.detail;
        let detail: string;
        if (typeof raw === "string") {
          detail = raw;
        } else if (Array.isArray(raw) && raw.length > 0) {
          detail = raw
            .map((e: Record<string, unknown>) => (e.msg as string) ?? "")
            .filter(Boolean)
            .join("; ");
        } else {
          detail = t("transactions.attachments.uploadFailedTitle");
        }
        showErrorToast(
          t("transactions.attachments.uploadFailedTitle"),
          detail || t("transactions.attachments.uploadFailedTitle"),
        );
      }
    }
  }

  async function handleAttachmentDelete(attachment: TransactionAttachment) {
    if (!transaction) return;
    try {
      await deleteAttachment.mutateAsync({
        transactionId: transaction.id,
        attachmentId: attachment.id,
      });
    } catch {
      showErrorToast(
        t("transactions.attachments.deleteFailedTitle"),
        t("transactions.attachments.deleteFailedTitle"),
      );
    }
  }

  async function handleAttachmentDownload(attachment: TransactionAttachment) {
    if (!transaction) return;
    try {
      await downloadAttachment.mutateAsync({
        transactionId: transaction.id,
        attachmentId: attachment.id,
      });
    } catch {
      showErrorToast(
        t("transactions.attachments.downloadFailedTitle"),
        t("transactions.attachments.downloadFailedTitle"),
      );
    }
  }

  const allCategories = categoryGroups.flatMap((g) => g.categories);
  const allAccounts = accountsList.filter(
    (a) => a.status === "active" || a.id === transaction?.accountId
  );
  const recurrentItems: RecurrentTransaction[] = (recurrentData?.items ?? []).map((rt) => ({
    id: rt.id,
    merchant: rt.merchant,
    cadence: rt.cadence as RecurrentTransaction["cadence"],
    anchorDate: rt.anchor_date,
    amount: rt.expected_amount,
    currency: rt.currency,
    status: rt.status as RecurrentTransaction["status"],
    category: "",
    categoryId: rt.category_id,
    categoryGroup: "",
    account: "",
    accountId: rt.account_id,
    isIncome: false,
    description: rt.description ?? "",
    notes: rt.notes ?? "",
    startDate: rt.start_date,
    endDate: rt.end_date,
    cycles: (rt.cycles ?? []).map((c: { billing_date: string; cycle_start: string; cycle_end: string; is_paid: boolean; transaction_id: number | null }) => ({
      billingDate: c.billing_date,
      cycleStart: c.cycle_start,
      cycleEnd: c.cycle_end,
      isPaid: c.is_paid,
      transactionId: c.transaction_id,
    })),
  }));

  // Items already linked this cycle (from backend), excluding the current transaction
  // An item is taken if any cycle is paid by a different transaction
  const takenIds = new Set<number>(
    recurrentItems
      .filter((rt) => rt.cycles.some((c) => c.isPaid && c.transactionId !== transaction?.id))
      .map((rt) => rt.id)
  );

  const initialLinkedId = transaction?.recurrentId ?? null;

  const [view, setView] = useState<SheetView>("edit");
  const [type, setType] = useState<"expense" | "income">(transaction && transaction.amount >= 0 ? "income" : "expense");
  const [amount, setAmount] = useState(transaction ? String(Math.abs(transaction.amount)) : "");
  const [date, setDate] = useState(transaction?.date ?? "");
  const [payee, setPayee] = useState(transaction?.payee ?? "");
  const [category, setCategory] = useState(transaction?.categoryId ? String(transaction.categoryId) : "");
  const [account, setAccount] = useState(transaction?.accountId ? String(transaction.accountId) : "");
  const [notes, setNotes] = useState(transaction?.notes ?? "");
  const [errors, setErrors] = useState<FormErrors>({});
  const [linkedRecurrentId, setLinkedRecurrentId] = useState<number | null>(initialLinkedId);

  const linkedRecurrent = linkedRecurrentId
    ? recurrentItems.find((rt) => rt.id === linkedRecurrentId) ?? null
    : null;

  function handleLink(recurrentId: number) {
    setLinkedRecurrentId(recurrentId);
    setView("edit");
  }

  function handleUnlink() {
    setLinkedRecurrentId(null);
    showSuccessToast(t("transactions.editSheet.unlinked"), t("transactions.editSheet.unlinkMessage"));
  }

  function validate(): boolean {
    const newErrors: FormErrors = {};
    const parsed = parseFloat(amount);
    if (!amount || isNaN(parsed) || parsed <= 0) newErrors.amount = t("transactions.addSheet.amountRequired");
    if (!payee.trim()) newErrors.payee = t("transactions.addSheet.payeeRequired");
    if (!date) newErrors.date = t("transactions.addSheet.dateRequired");
    if (!account) newErrors.account = t("transactions.addSheet.accountRequired");
    setErrors(newErrors);
    if (Object.keys(newErrors).length > 0) {
      showErrorToast(t("common.validationError"), Object.values(newErrors)[0]!);
      return false;
    }
    return true;
  }

  function handleSave() {
    if (!validate()) return;
    if (!transaction) return;
    const parsed = parseFloat(amount);
    updateTransaction.mutate(
      {
        id: transaction.id,
        date,
        payee: payee.trim(),
        amount: type === "expense" ? -parsed : parsed,
        currency: "USD",
        notes: notes.trim(),
        account_id: account ? Number(account) : null,
        category_id: category ? Number(category) : null,
        recurrent_id: linkedRecurrentId,
      },
      {
        onSuccess: () => {
          onOpenChange(false);
          showSuccessToast(t("transactions.editSheet.updated"), `${formatCurrency(parsed)} — ${payee}`);
        },
        onError: () => showErrorToast(t("transactions.editSheet.updateFailed"), t("transactions.editSheet.updateFailed")),
      },
    );
  }

  function handleClose() {
    onOpenChange(false);
    setView("edit");
  }

  return (
    <Sheet open={open && !!transaction} onOpenChange={(v) => { if (!v) handleClose(); else onOpenChange(v); }}>
      <SheetContent side="right" showCloseButton={false} className="w-full max-w-md bg-surface-container-lowest p-0 flex flex-col border-l border-outline-variant/15">

        {/* ─── Recurrence Options View ─── */}
        {transaction && view === "recurrence-options" && (
          <RecurrenceOptionsView
            onBack={() => setView("edit")}
            onCreateNew={() => setView("create-recurrent")}
            onClose={handleClose}
            onLink={handleLink}
            recurrentItems={recurrentItems}
            takenIds={takenIds}
          />
        )}

        {/* ─── Create Recurrent View ─── */}
        {transaction && view === "create-recurrent" && (
          <CreateRecurrentView
            onBack={() => setView("recurrence-options")}
            onClose={handleClose}
            onLink={handleLink}
            transaction={transaction}
            allCategories={allCategories}
            allAccounts={allAccounts}
          />
        )}

        {/* ─── Edit Transaction View ─── */}
        {transaction && view === "edit" && (
          <>
            <SheetHeader className="p-8 pb-4 flex flex-row justify-between items-center space-y-0">
              <SheetTitle className="text-2xl font-light tracking-tight text-on-surface">
                {t("transactions.editSheet.title")}
              </SheetTitle>
              <button
                onClick={handleClose}
                className="w-10 h-10 rounded-full hover:bg-surface-container-low transition-colors flex items-center justify-center"
              >
                <span className="material-symbols-outlined text-on-surface-variant">close</span>
              </button>
            </SheetHeader>

            <div className="flex-1 overflow-y-auto p-8 pt-4 space-y-8">
              {isReadOnly && (
                <div className="flex items-start gap-3 rounded-lg bg-surface-container-low px-4 py-3 text-xs text-on-surface-variant">
                  <span className="material-symbols-outlined text-base">lock</span>
                  <span>{t("common.readOnly")}</span>
                </div>
              )}
              {/* Amount */}
              <div className="space-y-4">
                <div className="flex justify-between items-center">
                  <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">{t("common.amount")}</label>
                  <div className="flex items-center gap-2">
                    <div className="flex bg-surface-container-low rounded-lg p-1">
                      <button
                        onClick={() => setType("expense")}
                        disabled={isReadOnly}
                        className={cn(
                          "px-3 py-1 rounded text-xs font-medium transition-all",
                          type === "expense" ? "bg-surface-container-lowest shadow-sm text-on-surface" : "text-on-surface-variant hover:text-on-surface",
                          isReadOnly && "opacity-70 cursor-not-allowed"
                        )}
                      >{t("common.moneyOut")}</button>
                      <button
                        onClick={() => setType("income")}
                        disabled={isReadOnly}
                        className={cn(
                          "px-3 py-1 rounded text-xs font-medium transition-all",
                          type === "income" ? "bg-surface-container-lowest shadow-sm text-on-surface" : "text-on-surface-variant hover:text-on-surface",
                          isReadOnly && "opacity-70 cursor-not-allowed"
                        )}
                      >{t("common.moneyIn")}</button>
                    </div>
                    <select className={cn("bg-surface-container-low border-none rounded-lg py-1 px-3 text-xs font-medium text-on-surface outline-none", isReadOnly && "opacity-70 cursor-not-allowed")} disabled={isReadOnly}>
                      <option>USD</option><option>EUR</option><option>COP</option>
                    </select>
                  </div>
                </div>
                <div className="relative group">
                  <div className="absolute left-4 top-1/2 -translate-y-1/2 text-2xl font-light text-on-surface-variant group-focus-within:text-on-surface transition-colors">$</div>
                  <input
                    value={amount}
                    onChange={(e) => { setAmount(e.target.value); setErrors((p) => ({ ...p, amount: undefined })); }}
                    className={cn(
                      "w-full bg-surface-container-low border-none rounded-lg py-6 pl-10 pr-6 text-3xl font-light tracking-tighter text-on-surface focus:ring-2 focus:ring-primary-container/5 transition-all placeholder:text-surface-dim outline-none",
                      errors.amount && "ring-2 ring-error/30",
                      isReadOnly && "opacity-70 cursor-not-allowed"
                    )}
                    placeholder="0.00" type="text" inputMode="decimal"
                    disabled={isReadOnly}
                  />
                </div>
                {errors.amount && <p className="text-xs font-medium text-error">{errors.amount}</p>}
              </div>

              {/* Date & Payee */}
              <div className="space-y-6">
                <div className="space-y-2">
                  <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">{t("common.date")}</label>
                  <div className="relative">
                    <input value={date} onChange={(e) => { setDate(e.target.value); setErrors((p) => ({ ...p, date: undefined })); }}
                      className={cn("w-full bg-surface-container-low border-none rounded-lg p-4 pr-12 text-on-surface focus:ring-2 focus:ring-primary-container/10 transition-shadow outline-none [&::-webkit-calendar-picker-indicator]:opacity-0 [&::-webkit-calendar-picker-indicator]:absolute [&::-webkit-calendar-picker-indicator]:right-0 [&::-webkit-calendar-picker-indicator]:w-12 [&::-webkit-calendar-picker-indicator]:h-full [&::-webkit-calendar-picker-indicator]:cursor-pointer", errors.date && "ring-2 ring-error/30", isReadOnly && "opacity-70 cursor-not-allowed")}
                      type="date" disabled={isReadOnly} />
                    <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 text-on-surface-variant pointer-events-none">calendar_today</span>
                  </div>
                  {errors.date && <p className="text-xs font-medium text-error">{errors.date}</p>}
                </div>
                <div className="space-y-2">
                  <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">{t("common.payee")}</label>
                  <div className="relative">
                    <input value={payee} onChange={(e) => { setPayee(e.target.value); setErrors((p) => ({ ...p, payee: undefined })); }}
                      className={cn(
                        "w-full bg-surface-container-low border-none rounded-lg p-4 text-on-surface focus:ring-2 focus:ring-primary-container/10 transition-shadow placeholder:text-surface-dim outline-none",
                        errors.payee && "ring-2 ring-error/30",
                        isReadOnly && "opacity-70 cursor-not-allowed"
                      )}
                      placeholder={t("transactions.addSheet.payeePlaceholder")} type="text" disabled={isReadOnly} />
                    <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 text-on-surface-variant pointer-events-none">store</span>
                  </div>
                  {errors.payee && <p className="text-xs font-medium text-error">{errors.payee}</p>}
                </div>
              </div>

              {/* Category & Account */}
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">{t("common.category")}</label>
                  <select value={category} onChange={(e) => setCategory(e.target.value)}
                    className={cn("w-full bg-surface-container-low border-none rounded-lg p-4 text-on-surface focus:ring-2 focus:ring-primary-container/10 appearance-none outline-none", isReadOnly && "opacity-70 cursor-not-allowed")}
                    disabled={isReadOnly}>
                    <option value="">{t("common.select")}</option>
                    {allCategories.map((c) => (<option key={c.id} value={c.id}>{c.name}</option>))}
                  </select>
                </div>
                <div className="space-y-2">
                  <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">{t("common.account")}</label>
                  <select value={account} onChange={(e) => { setAccount(e.target.value); setErrors((p) => ({ ...p, account: undefined })); }}
                    className={cn("w-full bg-surface-container-low border-none rounded-lg p-4 text-on-surface focus:ring-2 focus:ring-primary-container/10 appearance-none outline-none", errors.account && "ring-2 ring-error/30", isReadOnly && "opacity-70 cursor-not-allowed")}
                    disabled={isReadOnly}>
                    <option value="">{t("common.select")}</option>
                    {allAccounts.map((a) => (<option key={a.id} value={a.id}>{a.name}</option>))}
                  </select>
                  {errors.account && <p className="text-xs font-medium text-error">{errors.account}</p>}
                </div>
              </div>

              {/* Recurrence Section — read-only viewers see the link badge but no controls */}
              <div className="pt-2 border-t border-outline-variant/15 space-y-3">
                {linkedRecurrent ? (
                  <>
                    <div className="bg-surface-container-low p-4 rounded-xl flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <div className="w-9 h-9 rounded-lg bg-tertiary-fixed/20 flex items-center justify-center">
                          <span className="material-symbols-outlined text-on-tertiary-fixed-variant text-lg">autorenew</span>
                        </div>
                        <div>
                          <p className="text-sm font-semibold text-on-surface">{linkedRecurrent.merchant}</p>
                          <p className="text-[10px] text-on-surface-variant uppercase tracking-tight">
                            {linkedRecurrent.cadence} &bull; {linkedRecurrent.category}
                          </p>
                        </div>
                      </div>
                      {!isReadOnly && (
                        <button
                          onClick={handleUnlink}
                          className="text-xs font-bold text-error hover:underline transition-all"
                        >
                          {t("transactions.editSheet.unlinked")}
                        </button>
                      )}
                    </div>
                    <p className="text-[10px] text-on-surface-variant">
                      {t("transactions.editSheet.linkedInfo")}
                    </p>
                  </>
                ) : (
                  !isReadOnly && (
                    <button
                      onClick={() => setView("recurrence-options")}
                      className="w-full py-4 bg-primary-container text-on-primary font-medium rounded-lg hover:shadow-lg transition-all flex items-center justify-center gap-2"
                    >
                      <span className="material-symbols-outlined text-sm">autorenew</span>
                      {t("transactions.editSheet.convertToRecurrent")}
                    </button>
                  )
                )}
              </div>

              {/* Notes */}
              <div className="space-y-2">
                <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">{t("common.notes")}</label>
                <textarea value={notes} onChange={(e) => setNotes(e.target.value)}
                  className={cn("w-full bg-surface-container-low border-none rounded-lg p-4 text-on-surface focus:ring-2 focus:ring-primary-container/10 transition-shadow resize-none placeholder:text-surface-dim outline-none", isReadOnly && "opacity-70 cursor-not-allowed")}
                  placeholder={t("transactions.addSheet.notesPlaceholder")} rows={3} disabled={isReadOnly} />
              </div>

              {/* Attachments */}
              <div className="space-y-2">
                <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">
                  {t("transactions.attachments.title")}
                </label>
                {!isReadOnly && (
                  <AttachmentUploader
                    onFilesSelected={handleAttachmentUpload}
                    remainingSlots={remainingAttachmentSlots}
                    disabled={uploadAttachment.isPending}
                  />
                )}
                <AttachmentList
                  attachments={attachments}
                  onDownload={handleAttachmentDownload}
                  onDelete={isReadOnly ? undefined : handleAttachmentDelete}
                  downloadingId={
                    downloadAttachment.isPending
                      ? (downloadAttachment.variables?.attachmentId ?? null)
                      : null
                  }
                  deletingId={
                    deleteAttachment.isPending
                      ? (deleteAttachment.variables?.attachmentId ?? null)
                      : null
                  }
                />
              </div>
            </div>

            {/* Footer */}
            <div className="p-8 border-t border-outline-variant/15 glass-nav flex flex-col gap-3">
              {!isReadOnly && (
                <button onClick={handleSave}
                  className="w-full py-4 bg-primary-container text-on-primary font-medium rounded-lg hover:shadow-lg transition-all flex items-center justify-center gap-2">
                  <span className="material-symbols-outlined text-sm">save</span>
                  {t("transactions.editSheet.saveChanges")}
                </button>
              )}
              <button onClick={handleClose}
                className="w-full py-4 bg-secondary-container text-on-secondary-container font-medium rounded-lg hover:bg-surface-container-high transition-all">
                {isReadOnly ? t("common.close") : t("common.cancel")}
              </button>
            </div>
          </>
        )}

      </SheetContent>
    </Sheet>
  );
}
