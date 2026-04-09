"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import { formatCurrency } from "@/lib/currency";
import { useAllCategoryGroups } from "@/hooks/use-categories";
import { useAllAccounts } from "@/hooks/use-accounts";
import { useCreateTransaction } from "@/hooks/use-transactions";
import { useUploadAttachment } from "@/hooks/use-transaction-attachments";
import { AttachmentUploader } from "@/components/transactions/attachment-uploader";
import { AttachmentList } from "@/components/transactions/attachment-list";
import type { TransactionAttachment } from "@/types";

const MAX_ATTACHMENTS_PER_TRANSACTION = 5;

interface AddTransactionSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

interface FormErrors {
  amount?: string;
  payee?: string;
  date?: string;
  account?: string;
}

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

export function AddTransactionSheet({ open, onOpenChange }: AddTransactionSheetProps) {
  const { t } = useTranslation();
  const { data: categoryGroups = [] } = useAllCategoryGroups();
  const { data: accounts = [] } = useAllAccounts();
  const createTransaction = useCreateTransaction();

  const [type, setType] = useState<"expense" | "income">("expense");
  const [amount, setAmount] = useState("");
  const [date, setDate] = useState("");
  const [payee, setPayee] = useState("");
  const [category, setCategory] = useState("");
  const defaultAccountId = accounts.find((a) => a.isDefault)?.id;
  const [account, setAccount] = useState(() =>
    defaultAccountId ? String(defaultAccountId) : ""
  );
  const [notes, setNotes] = useState("");
  const [errors, setErrors] = useState<FormErrors>({});
  const [pendingAttachments, setPendingAttachments] = useState<File[]>([]);
  const uploadAttachment = useUploadAttachment();

  const activeAccounts = accounts.filter((a) => a.status === "active");
  const allCategories = categoryGroups.flatMap((g: { categories: { id: number; name: string }[] }) => g.categories);

  function resetForm() {
    setAmount("");
    setDate("");
    setPayee("");
    setCategory("");
    setAccount("");
    setNotes("");
    setErrors({});
    setType("expense");
    setPendingAttachments([]);
  }

  function validate(): boolean {
    const newErrors: FormErrors = {};

    const parsed = parseFloat(amount);
    if (!amount || isNaN(parsed) || parsed <= 0) {
      newErrors.amount = t("transactions.addSheet.amountRequired");
    }
    if (!payee.trim()) {
      newErrors.payee = t("transactions.addSheet.payeeRequired");
    }
    if (!date) {
      newErrors.date = t("transactions.addSheet.dateRequired");
    }
    if (!account) {
      newErrors.account = t("transactions.addSheet.accountRequired");
    }

    setErrors(newErrors);

    if (Object.keys(newErrors).length > 0) {
      const firstError = Object.values(newErrors)[0];
      showErrorToast(t("common.validationError"), firstError);
      return false;
    }
    return true;
  }

  async function handleSave() {
    if (!validate()) return;
    const parsed = parseFloat(amount);
    try {
      const created = await createTransaction.mutateAsync({
        date,
        payee: payee.trim(),
        amount: type === "expense" ? -parsed : parsed,
        currency: "USD",
        notes: notes.trim(),
        account_id: account ? Number(account) : null,
        category_id: category ? Number(category) : null,
      });

      // Upload attachments in parallel against the newly created transaction.
      // Individual failures are toasted but never roll back the saved row.
      if (pendingAttachments.length > 0 && created.id) {
        const uploads = await Promise.allSettled(
          pendingAttachments.map((file) =>
            uploadAttachment.mutateAsync({
              transactionId: created.id,
              file,
            }),
          ),
        );
        const failures = uploads.filter((r) => r.status === "rejected").length;
        if (failures > 0) {
          showErrorToast(
            t("transactions.attachments.uploadFailedTitle"),
            t("transactions.attachments.uploadFailedDetail", {
              count: failures,
            }),
          );
        }
      }

      onOpenChange(false);
      showSuccessToast(t("transactions.addSheet.saved"), `${formatCurrency(parsed)} — ${payee}`);
      resetForm();
    } catch {
      showErrorToast(
        t("transactions.addSheet.saveFailed"),
        t("transactions.addSheet.saveFailed"),
      );
    }
  }

  const remainingSlots =
    MAX_ATTACHMENTS_PER_TRANSACTION - pendingAttachments.length;

  function handleFilesSelected(files: File[]) {
    setPendingAttachments((prev) => [...prev, ...files]);
  }

  function handleRemovePending(index: number) {
    setPendingAttachments((prev) => prev.filter((_, i) => i !== index));
  }

  // Bridge the plain File list onto the AttachmentList presentational component
  // by building lightweight placeholder rows with the same shape.
  const pendingRows: TransactionAttachment[] = pendingAttachments.map(
    (file, index) => ({
      id: -1 - index, // negative ids — sentinel values never mapped to real rows
      transactionId: 0,
      fileName: file.name,
      fileSize: file.size,
      mimeType: file.type || "application/octet-stream",
      scanStatus: "pending",
      scanDetails: null,
      scanCompletedAt: null,
      uploadedByUserId: 0,
      createdAt: new Date().toISOString(),
    }),
  );

  function handleClose() {
    onOpenChange(false);
    resetForm();
  }

  return (
    <Sheet open={open} onOpenChange={(v) => { if (!v) handleClose(); else onOpenChange(v); }}>
      <SheetContent side="right" showCloseButton={false} className="w-full max-w-md bg-surface-container-lowest p-0 flex flex-col border-l border-outline-variant/15">
        {/* Header */}
        <SheetHeader className="p-8 pb-4 flex flex-row justify-between items-center space-y-0">
          <SheetTitle className="text-2xl font-light tracking-tight text-on-surface">
            {t("transactions.addSheet.title")}
          </SheetTitle>
          <button
            onClick={handleClose}
            className="w-10 h-10 rounded-full hover:bg-surface-container-low transition-colors flex items-center justify-center"
          >
            <span className="material-symbols-outlined text-on-surface-variant">close</span>
          </button>
        </SheetHeader>

        {/* Form Content */}
        <div className="flex-1 overflow-y-auto p-8 pt-4 space-y-8">
          {/* Amount */}
          <div className="space-y-4">
            <div className="flex justify-between items-center">
              <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">
                {t("common.amount")}
              </label>
              <div className="flex items-center gap-2">
                <div className="flex bg-surface-container-low rounded-lg p-1">
                  <button
                    onClick={() => setType("expense")}
                    className={cn(
                      "px-3 py-1 rounded text-xs font-medium transition-all",
                      type === "expense"
                        ? "bg-surface-container-lowest shadow-sm text-on-surface"
                        : "text-on-surface-variant hover:text-on-surface"
                    )}
                  >
                    {t("common.moneyOut")}
                  </button>
                  <button
                    onClick={() => setType("income")}
                    className={cn(
                      "px-3 py-1 rounded text-xs font-medium transition-all",
                      type === "income"
                        ? "bg-surface-container-lowest shadow-sm text-on-surface"
                        : "text-on-surface-variant hover:text-on-surface"
                    )}
                  >
                    {t("common.moneyIn")}
                  </button>
                </div>
                <select className="bg-surface-container-low border-none rounded-lg py-1 px-3 text-xs font-medium text-on-surface outline-none">
                  <option>USD</option>
                  <option>EUR</option>
                  <option>COP</option>
                </select>
              </div>
            </div>
            <div className="relative group">
              <div className="absolute left-4 top-1/2 -translate-y-1/2 text-2xl font-light text-on-surface-variant group-focus-within:text-on-surface transition-colors">
                $
              </div>
              <input
                value={amount}
                onChange={(e) => { setAmount(e.target.value); setErrors((p) => ({ ...p, amount: undefined })); }}
                className={cn(
                  "w-full bg-surface-container-low border-none rounded-lg py-6 pl-10 pr-6 text-3xl font-light tracking-tighter text-on-surface focus:ring-2 focus:ring-primary-container/5 transition-all placeholder:text-surface-dim outline-none",
                  errors.amount && "ring-2 ring-error/30"
                )}
                placeholder="0.00"
                type="text"
                inputMode="decimal"
              />
            </div>
            {errors.amount && (
              <p className="text-xs font-medium text-error">{errors.amount}</p>
            )}
          </div>

          {/* Date & Payee */}
          <div className="space-y-6">
            <div className="space-y-2">
              <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">
                {t("common.date")}
              </label>
              <div className="relative">
                <input
                  value={date}
                  onChange={(e) => { setDate(e.target.value); setErrors((p) => ({ ...p, date: undefined })); }}
                  className={cn(
                    "w-full bg-surface-container-low border-none rounded-lg p-4 pr-12 text-on-surface focus:ring-2 focus:ring-primary-container/10 transition-shadow outline-none [&::-webkit-calendar-picker-indicator]:opacity-0 [&::-webkit-calendar-picker-indicator]:absolute [&::-webkit-calendar-picker-indicator]:right-0 [&::-webkit-calendar-picker-indicator]:w-12 [&::-webkit-calendar-picker-indicator]:h-full [&::-webkit-calendar-picker-indicator]:cursor-pointer",
                    errors.date && "ring-2 ring-error/30"
                  )}
                  type="date"
                />
                <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 text-on-surface-variant pointer-events-none">
                  calendar_today
                </span>
              </div>
              {errors.date && (
                <p className="text-xs font-medium text-error">{errors.date}</p>
              )}
            </div>
            <div className="space-y-2">
              <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">
                {t("common.payee")}
              </label>
              <div className="relative">
                <input
                  value={payee}
                  onChange={(e) => { setPayee(e.target.value); setErrors((p) => ({ ...p, payee: undefined })); }}
                  className={cn(
                    "w-full bg-surface-container-low border-none rounded-lg p-4 text-on-surface focus:ring-2 focus:ring-primary-container/10 transition-shadow placeholder:text-surface-dim outline-none",
                    errors.payee && "ring-2 ring-error/30"
                  )}
                  placeholder={t("transactions.addSheet.payeePlaceholder")}
                  type="text"
                />
                <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 text-on-surface-variant pointer-events-none">
                  store
                </span>
              </div>
              {errors.payee && (
                <p className="text-xs font-medium text-error">{errors.payee}</p>
              )}
            </div>
          </div>

          {/* Category & Account */}
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">
                {t("common.category")}
              </label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full bg-surface-container-low border-none rounded-lg p-4 text-on-surface focus:ring-2 focus:ring-primary-container/10 appearance-none outline-none"
              >
                <option value="">{t("common.select")}</option>
                {allCategories.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
            </div>
            <div className="space-y-2">
              <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">
                {t("common.account")}
              </label>
              <select
                value={account}
                onChange={(e) => { setAccount(e.target.value); setErrors((p) => ({ ...p, account: undefined })); }}
                className={cn(
                  "w-full bg-surface-container-low border-none rounded-lg p-4 text-on-surface focus:ring-2 focus:ring-primary-container/10 appearance-none outline-none",
                  errors.account && "ring-2 ring-error/30"
                )}
              >
                <option value="">{t("common.select")}</option>
                {activeAccounts.map((a) => (
                  <option key={a.id} value={a.id}>{a.name}</option>
                ))}
              </select>
              {errors.account && (
                <p className="text-xs font-medium text-error">{errors.account}</p>
              )}
            </div>
          </div>

          {/* Notes */}
          <div className="space-y-2">
            <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">
              {t("common.notes")}
            </label>
            <textarea
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              className="w-full bg-surface-container-low border-none rounded-lg p-4 text-on-surface focus:ring-2 focus:ring-primary-container/10 transition-shadow resize-none placeholder:text-surface-dim outline-none"
              placeholder={t("transactions.addSheet.notesPlaceholder")}
              rows={4}
            />
          </div>

          {/* Attachments */}
          <div className="space-y-2">
            <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">
              {t("transactions.attachments.title")}
            </label>
            <AttachmentUploader
              onFilesSelected={handleFilesSelected}
              remainingSlots={remainingSlots}
            />
            {pendingRows.length > 0 && (
              <AttachmentList
                attachments={pendingRows}
                onDelete={(row) => {
                  const index = -1 - row.id;
                  handleRemovePending(index);
                }}
              />
            )}
          </div>
        </div>

        {/* Footer */}
        <div className="p-8 border-t border-outline-variant/15 glass-nav flex flex-col gap-3">
          <button
            onClick={handleSave}
            disabled={createTransaction.isPending}
            className="w-full py-4 bg-primary-container text-on-primary font-medium rounded-lg hover:shadow-lg transition-all flex items-center justify-center gap-2 disabled:opacity-60"
          >
            <span className="material-symbols-outlined text-sm">save</span>
            {createTransaction.isPending ? t("common.saving") : t("transactions.addSheet.saveTransaction")}
          </button>
          <button
            onClick={handleClose}
            className="w-full py-4 bg-secondary-container text-on-secondary-container font-medium rounded-lg hover:bg-surface-container-high transition-all"
          >
            {t("common.cancel")}
          </button>
        </div>
      </SheetContent>
    </Sheet>
  );
}
