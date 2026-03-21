"use client";

import { PageHeader } from "@/components/layout/page-header";

const currencies = [
  "United States Dollar (USD)",
  "Euro (EUR)",
  "British Pound (GBP)",
  "Colombian Peso (COP)",
];

const locales = [
  "English (United States): $123,456,789.00",
  "Spanish (Colombia): $123.456.789,00",
  "German (Germany): 123.456.789,00 \u20AC",
];

export default function SettingsPage() {
  return (
    <div className="max-w-2xl mx-auto">
      <PageHeader
        title="Settings"
        subtitle="Configure your workspace and ledger preferences."
      />
      <div className="space-y-12">
        <section>
          <div className="flex items-center gap-3 mb-6">
            <span className="w-1 h-6 bg-primary rounded-full" />
            <h3 className="text-xs font-bold uppercase tracking-[0.2em] text-on-surface-variant">
              Details
            </h3>
          </div>
          <div className="bg-surface-container-lowest rounded shadow-ambient p-8 space-y-8 border border-outline-variant/10">
            {/* Budget Name */}
            <div className="space-y-3">
              <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">
                Budget&apos;s Name
              </label>
              <input
                type="text"
                defaultValue="Cashu"
                className="w-full bg-surface-container-low border border-outline-variant/20 rounded py-4 px-5 text-on-surface focus:ring-2 focus:ring-primary transition-all outline-none font-medium"
              />
            </div>

            {/* Primary Currency */}
            <div className="space-y-3">
              <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">
                Primary Currency
              </label>
              <div className="relative">
                <select className="w-full bg-surface-container-low border border-outline-variant/20 rounded py-4 px-5 text-on-surface appearance-none focus:ring-2 focus:ring-primary transition-all outline-none font-medium">
                  {currencies.map((c) => (
                    <option key={c}>{c}</option>
                  ))}
                </select>
                <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant">
                  expand_more
                </span>
              </div>
            </div>

            {/* Supported Currencies */}
            <div className="space-y-3">
              <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">
                Supported Currencies
              </label>
              <div className="w-full bg-surface-container-low border border-outline-variant/20 rounded p-4 flex flex-wrap gap-2 min-h-[56px] items-center">
                {["United States Dollar (USD)", "Colombian Peso (COP)"].map(
                  (c) => (
                    <div
                      key={c}
                      className="bg-primary text-on-primary px-3 py-1.5 rounded text-xs font-semibold flex items-center gap-2"
                    >
                      {c}
                      <button className="material-symbols-outlined text-[14px] opacity-70 hover:opacity-100">
                        close
                      </button>
                    </div>
                  )
                )}
                <input
                  className="bg-transparent border-none focus:ring-0 text-sm font-medium placeholder:text-outline p-0 ml-2 outline-none"
                  placeholder="Add more..."
                  type="text"
                />
              </div>
            </div>

            {/* Currency Locale */}
            <div className="space-y-3">
              <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">
                Currency Locale
              </label>
              <div className="relative">
                <select className="w-full bg-surface-container-low border border-outline-variant/20 rounded py-4 px-5 text-on-surface appearance-none focus:ring-2 focus:ring-primary transition-all outline-none font-medium">
                  {locales.map((l) => (
                    <option key={l}>{l}</option>
                  ))}
                </select>
                <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant">
                  expand_more
                </span>
              </div>
            </div>
          </div>
        </section>

        <div className="pt-4 flex flex-col gap-4">
          <button className="w-full bg-primary text-on-primary py-5 px-6 rounded font-bold tracking-widest text-xs hover:opacity-95 active:scale-[0.98] transition-all shadow-xl shadow-primary/20 uppercase flex items-center justify-center gap-2">
            <span className="material-symbols-outlined text-sm">save</span>
            Save Changes
          </button>
          <button className="w-full py-5 px-6 rounded font-bold tracking-widest text-xs text-on-surface-variant hover:bg-surface-container transition-all uppercase">
            Cancel
          </button>
        </div>
      </div>
    </div>
  );
}
