"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { Download, FileSpreadsheet, Plus, Trash2 } from "lucide-react";
import {
  format,
  label,
  writable,
  type Page,
  type Row,
} from "../lib/dashboard";
import { Records, Tabs, useWorkspace } from "./ui";

type MasterCache = {
  outlets: Row[];
  dishes: Row[];
  categories: Row[];
  ingredients: Row[];
  units: Row[];
  suppliers: Row[];
  customers: Row[];
  policies: Row[];
  purchases: Row[];
  purchaseLines: Row[];
  lots: Row[];
  batches: Row[];
  events: Row[];
};

function useMasters(): { data: MasterCache | null; loading: boolean; error: string } {
  const { client } = useWorkspace();
  const [data, setData] = useState<MasterCache | null>(null);
  const [error, setError] = useState("");
  const rev = client.scope.revision;

  useEffect(() => {
    let live = true;
    const resources = [
      ["outlets", "records/outlet?limit=50"],
      ["dishes", "records/dish?limit=200"],
      ["categories", "records/category?limit=50"],
      ["ingredients", "records/ingredient?limit=200"],
      ["units", "records/unit?limit=20"],
      ["suppliers", "records/supplier?limit=100"],
      ["customers", "records/customer?limit=200"],
      ["policies", "records/stock-policy?limit=200"],
      ["purchases", "records/purchase?sort=-id&limit=100"],
      ["purchaseLines", "records/purchase-line?sort=-id&limit=100"],
      ["lots", "records/stock-lot?sort=-id&limit=100"],
      ["batches", "records/prep-batch?sort=-id&limit=100"],
      ["events", "records/event?sort=-id&limit=100"],
    ] as const;

    const jobs = resources.map(([k, p]) => {
      const sep = p.includes("?") ? "&" : "?";
      return [k, client.get(`${p}${sep}revision=${rev}`)] as const;
    });

    Promise.all(jobs.map(async ([k, j]) => [k, ((await j.promise) as Page).items] as const))
      .then((entries) => {
        if (live) {
          setError("");
          setData(Object.fromEntries(entries) as unknown as MasterCache);
        }
      })
      .catch((e) => {
        if (live) setError((e as Error).message);
      });

    return () => {
      live = false;
      jobs.forEach(([, j]) => j.release());
    };
  }, [client, rev]);

  return { data, loading: !data && !error, error };
}

export function Operations() {
  const { client, refresh } = useWorkspace();
  const c = client.scope;
  const revRef = useRef(c.revision);
  useEffect(() => {
    revRef.current = c.revision;
  }, [c.revision]);
  const [section, setSection] = useState("sales");
  const { data: masters, loading, error: masterErr } = useMasters();
  const [feedback, setFeedback] = useState<{ kind: "ok" | "err"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  if (!writable(c)) {
    return (
      <section className="surface-card">
        <p className="notice-banner">Read-only workspace snapshot. Operational entries are disabled.</p>
      </section>
    );
  }

  async function submitCommand(path: string, body: Row, successMsg: string) {
    if (busy) return;
    setBusy(true);
    setFeedback(null);
    try {
      const expectedRev = Math.max(c.revision, revRef.current);
      const res = await client.send<{ revision: number; command_id: number }>(
        path,
        { ...body, expected_revision: expectedRev, business_date: c.coverage[1] },
        crypto.randomUUID(),
      );
      revRef.current = res.revision;
      await refresh();
      setFeedback({ kind: "ok", text: `${successMsg} (Revision ${res.revision})` });
    } catch (err) {
      setFeedback({ kind: "err", text: (err as Error).message });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="module-stack">
      <div className="module-bar">
        <Tabs
          values={["sales", "inventory", "waste", "catering", "catalogue", "import_export"]}
          value={section}
          change={(v) => {
            setSection(v);
            setFeedback(null);
          }}
          labels={{
            sales: "Sales Order",
            inventory: "Purchasing & Stock",
            waste: "Food Waste",
            catering: "Catering & Expenses",
            catalogue: "Menu & Masters",
            import_export: "Import & Export",
          }}
        />
        <button
          type="button"
          className="btn-secondary btn-sm"
          onClick={() => void client.downloadWorkbook()}
        >
          <Download size={14} /> Export Live Workbook (.xlsx)
        </button>
      </div>

      {feedback && (
        <div
          className={feedback.kind === "ok" ? "notice-banner" : "alert-banner"}
          role={feedback.kind === "ok" ? "status" : "alert"}
        >
          {feedback.text}
        </div>
      )}
      {masterErr && (
        <div className="alert-banner" role="alert">
          {masterErr}
        </div>
      )}
      {loading || !masters ? (
        <section className="surface-card pending skeleton-panel" role="status">
          <div className="skeleton-line wide" />
          <div className="skeleton-line" />
        </section>
      ) : (
        <>
          {section === "sales" && (
            <SalesOrderForm masters={masters} busy={busy} onSubmit={submitCommand} />
          )}
          {section === "inventory" && (
            <InventoryOpsForms masters={masters} busy={busy} onSubmit={submitCommand} />
          )}
          {section === "waste" && (
            <WasteForm masters={masters} busy={busy} onSubmit={submitCommand} />
          )}
          {section === "catering" && (
            <CateringExpenseForms masters={masters} busy={busy} onSubmit={submitCommand} />
          )}
          {section === "catalogue" && (
            <CatalogueForms masters={masters} busy={busy} onSubmit={submitCommand} />
          )}
          {section === "import_export" && (
            <ImportExportPanel
              onCommitted={(msg) => {
                setFeedback({ kind: "ok", text: msg });
                refresh(msg);
              }}
            />
          )}
        </>
      )}

      <RegisterBrowser />
    </div>
  );
}

function SalesOrderForm({
  masters,
  busy,
  onSubmit,
}: {
  masters: MasterCache;
  busy: boolean;
  onSubmit: (path: string, body: Row, msg: string) => Promise<void>;
}) {
  const [outletId, setOutletId] = useState(String(masters.outlets[0]?.id ?? "1"));
  const [channel, setChannel] = useState("dine_in");
  const [payment, setPayment] = useState("upi");
  const [customerId, setCustomerId] = useState("");
  const [discount, setDiscount] = useState("0");
  const [lines, setLines] = useState<Array<{ dish_id: string; qty: number }>>([
    { dish_id: String(masters.dishes[0]?.id ?? "1"), qty: 1 },
  ]);

  const dishById = new Map(masters.dishes.map((d) => [String(d.id), d]));
  const subtotal = lines.reduce(
    (sum, l) => sum + Number(dishById.get(l.dish_id)?.unit_price ?? 0) * l.qty,
    0,
  );
  const discNum = Number(discount || 0);
  const net = Math.max(0, subtotal - (Number.isFinite(discNum) ? discNum : 0));
  const gst = net * 0.05;
  const total = net + gst;

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    void onSubmit(
      "orders/record",
      {
        outlet_id: Number(outletId),
        customer_id: customerId ? Number(customerId) : null,
        channel,
        payment_method: payment,
        discount: discount || "0",
        lines: lines.map((l) => ({ dish_id: Number(l.dish_id), qty: l.qty })),
      },
      "Sales order recorded and inventory deducted",
    );
  }

  return (
    <section className="surface-card">
      <div className="card-header-row">
        <h2>Record Restaurant Sales Order</h2>
      </div>

      <form onSubmit={handleSubmit} className="ops-form">
        <div className="form-grid">
          <label className="field-control">
            <span>Kitchen / Outlet</span>
            <select value={outletId} onChange={(e) => setOutletId(e.target.value)} required>
              {masters.outlets.map((o) => (
                <option key={String(o.id)} value={String(o.id)}>
                  {String(o.name)}
                </option>
              ))}
            </select>
          </label>
          <label className="field-control">
            <span>Order Channel</span>
            <select value={channel} onChange={(e) => setChannel(e.target.value)}>
              <option value="dine_in">Dine-in</option>
              <option value="delivery">Delivery</option>
              <option value="takeaway">Takeaway</option>
            </select>
          </label>
          <label className="field-control">
            <span>Payment Method</span>
            <select value={payment} onChange={(e) => setPayment(e.target.value)}>
              <option value="upi">UPI</option>
              <option value="card">Card</option>
              <option value="cash">Cash</option>
              <option value="corporate">Corporate Account</option>
            </select>
          </label>
          <label className="field-control">
            <span>Customer (optional)</span>
            <select value={customerId} onChange={(e) => setCustomerId(e.target.value)}>
              <option value="">Walk-in / Anonymous</option>
              {masters.customers.map((cu) => (
                <option key={String(cu.id)} value={String(cu.id)}>
                  {String(cu.pseudonym)}
                </option>
              ))}
            </select>
          </label>
        </div>

        <div className="line-builder">
          <div className="card-header-row">
            <h3>Order Line Items</h3>
            <button
              type="button"
              className="btn-secondary btn-sm"
              onClick={() =>
                setLines([...lines, { dish_id: String(masters.dishes[0]?.id ?? "1"), qty: 1 }])
              }
            >
              <Plus size={14} /> Add Dish
            </button>
          </div>
          {lines.map((line, idx) => (
            <div key={idx} className="line-row">
              <label className="field-control flex-grow">
                <span>Dish</span>
                <select
                  value={line.dish_id}
                  onChange={(e) => {
                    const copy = [...lines];
                    copy[idx] = { ...copy[idx], dish_id: e.target.value };
                    setLines(copy);
                  }}
                >
                  {masters.dishes.map((d) => (
                    <option key={String(d.id)} value={String(d.id)}>
                      {String(d.name)} · {format(d.unit_price, "INR")}
                    </option>
                  ))}
                </select>
              </label>
              <label className="field-control qty-col">
                <span>Qty</span>
                <input
                  type="number"
                  min={1}
                  max={500}
                  value={line.qty}
                  onChange={(e) => {
                    const copy = [...lines];
                    copy[idx] = { ...copy[idx], qty: Math.max(1, Number(e.target.value) || 1) };
                    setLines(copy);
                  }}
                />
              </label>
              {lines.length > 1 && (
                <button
                  type="button"
                  className="btn-ghost btn-sm remove-line"
                  aria-label="Remove item"
                  onClick={() => setLines(lines.filter((_, i) => i !== idx))}
                >
                  <Trash2 size={15} />
                </button>
              )}
            </div>
          ))}
        </div>

        <div className="form-grid">
          <label className="field-control">
            <span>Order Discount (INR)</span>
            <input
              type="number"
              step="0.01"
              min={0}
              max={subtotal}
              value={discount}
              onChange={(e) => setDiscount(e.target.value)}
            />
          </label>
          <div className="order-preview">
            <div>
              <span>Subtotal</span>
              <strong className="tabular">{format(subtotal, "INR")}</strong>
            </div>
            <div>
              <span>Est. 5% GST</span>
              <strong className="tabular">{format(gst, "INR")}</strong>
            </div>
            <div className="preview-total">
              <span>Amount Due</span>
              <strong className="tabular">{format(total, "INR")}</strong>
            </div>
          </div>
        </div>

        <div className="form-actions">
          <button type="submit" className="btn-primary" disabled={busy}>
            {busy ? "Recording order..." : "Complete & Record Order"}
          </button>
        </div>
      </form>
    </section>
  );
}

function InventoryOpsForms({
  masters,
  busy,
  onSubmit,
}: {
  masters: MasterCache;
  busy: boolean;
  onSubmit: (path: string, body: Row, msg: string) => Promise<void>;
}) {
  const { client } = useWorkspace();
  const ingMap = new Map(masters.ingredients.map((i) => [String(i.id), i]));
  const outMap = new Map(masters.outlets.map((o) => [String(o.id), String(o.name)]));
  const supMap = new Map(masters.suppliers.map((s) => [String(s.id), String(s.code)]));
  const poStatusMap = new Map(masters.purchases.map((p) => [String(p.id), String(p.status)]));

  const openLines = masters.purchaseLines.filter((pl) => {
    const st = poStatusMap.get(String(pl.purchase_id));
    return st === "ordered" || st === "partial";
  });

  const [policyId, setPolicyId] = useState(String(masters.policies[0]?.id ?? ""));
  const [poQty, setPoQty] = useState("500");
  const [poCost, setPoCost] = useState("0.50");
  const [dueOn, setDueOn] = useState(client.scope.coverage[1]);

  const [recvLineId, setRecvLineId] = useState(String(openLines[0]?.id ?? ""));
  const [recvQty, setRecvQty] = useState("500");
  const [recvCost, setRecvCost] = useState("0.50");
  const [expiry, setExpiry] = useState("2026-12-15");

  const [adjLotId, setAdjLotId] = useState(String(masters.lots[0]?.id ?? ""));
  const [adjQty, setAdjQty] = useState("10");

  return (
    <div className="overview-split">
      <section className="surface-card">
        <h2>Place Purchase Order</h2>
        <form
          className="ops-form"
          onSubmit={(e) => {
            e.preventDefault();
            void onSubmit(
              "purchases",
              {
                policy_id: Number(policyId),
                ordered_qty: poQty,
                agreed_cost: poCost,
                due_on: dueOn,
              },
              "Purchase order placed",
            );
          }}
        >
          <label className="field-control">
            <span>Kitchen · Ingredient · Supplier</span>
            <select value={policyId} onChange={(e) => setPolicyId(e.target.value)} required>
              {masters.policies.map((p) => (
                <option key={String(p.id)} value={String(p.id)}>
                  {outMap.get(String(p.outlet_id))} · {String(ingMap.get(String(p.ingredient_id))?.name)} ·{" "}
                  {supMap.get(String(p.supplier_id))}
                </option>
              ))}
            </select>
          </label>
          <div className="form-grid">
            <label className="field-control">
              <span>Order Quantity (base unit)</span>
              <input type="number" step="0.01" min={1} value={poQty} onChange={(e) => setPoQty(e.target.value)} required />
            </label>
            <label className="field-control">
              <span>Agreed Cost (INR / unit)</span>
              <input type="number" step="0.0001" min={0} value={poCost} onChange={(e) => setPoCost(e.target.value)} required />
            </label>
            <label className="field-control">
              <span>Expected Delivery</span>
              <input type="date" min={client.scope.coverage[1]} value={dueOn} onChange={(e) => setDueOn(e.target.value)} required />
            </label>
          </div>
          <button type="submit" className="btn-primary" disabled={busy}>
            Create Purchase Order
          </button>
        </form>
      </section>

      <section className="surface-card">
        <h2>Receive Stock Delivery</h2>
        {openLines.length === 0 ? (
          <p className="empty-state">No open purchase orders awaiting delivery. Place a purchase order first.</p>
        ) : (
          <form
            className="ops-form"
            onSubmit={(e) => {
              e.preventDefault();
              void onSubmit(
                "receipts",
                {
                  purchase_line_id: Number(recvLineId || openLines[0].id),
                  qty: recvQty,
                  unit_cost: recvCost,
                  expiry_date: expiry,
                },
                "Stock lot received into inventory",
              );
            }}
          >
            <label className="field-control">
              <span>Open Purchase Order Line</span>
              <select value={recvLineId || String(openLines[0].id)} onChange={(e) => setRecvLineId(e.target.value)} required>
                {openLines.map((pl) => (
                  <option key={String(pl.id)} value={String(pl.id)}>
                    PO #{String(pl.purchase_id)} · {outMap.get(String(pl.outlet_id))} ·{" "}
                    {String(ingMap.get(String(pl.ingredient_id))?.name)} ({String(pl.ordered_qty)} ordered)
                  </option>
                ))}
              </select>
            </label>
            <div className="form-grid">
              <label className="field-control">
                <span>Received Qty</span>
                <input type="number" step="0.01" min={1} value={recvQty} onChange={(e) => setRecvQty(e.target.value)} required />
              </label>
              <label className="field-control">
                <span>Unit Cost (INR)</span>
                <input type="number" step="0.0001" min={0} value={recvCost} onChange={(e) => setRecvCost(e.target.value)} required />
              </label>
              <label className="field-control">
                <span>Lot Expiry Date</span>
                <input type="date" min="2026-12-01" value={expiry} onChange={(e) => setExpiry(e.target.value)} required />
              </label>
            </div>
            <button type="submit" className="btn-primary" disabled={busy}>
              Confirm Stock Receipt
            </button>
          </form>
        )}
      </section>

      <section className="surface-card span-full">
        <h2>Record Inventory Shrinkage Adjustment</h2>
        <form
          className="ops-form"
          onSubmit={(e) => {
            e.preventDefault();
            void onSubmit(
              "adjustments",
              { lot_id: Number(adjLotId), qty: adjQty, reason: "shrinkage" },
              "Shrinkage adjustment posted",
            );
          }}
        >
          <div className="form-grid">
            <label className="field-control">
              <span>Stock Lot</span>
              <select value={adjLotId} onChange={(e) => setAdjLotId(e.target.value)} required>
                {masters.lots.slice(0, 80).map((l) => (
                  <option key={String(l.id)} value={String(l.id)}>
                    {outMap.get(String(l.outlet_id))} · {String(ingMap.get(String(l.ingredient_id))?.name)} · Exp{" "}
                    {String(l.expiry_date)}
                  </option>
                ))}
              </select>
            </label>
            <label className="field-control">
              <span>Shrinkage Quantity</span>
              <input type="number" step="0.01" min={0.01} value={adjQty} onChange={(e) => setAdjQty(e.target.value)} required />
            </label>
          </div>
          <button type="submit" className="btn-secondary" disabled={busy}>
            Post Shrinkage Adjustment
          </button>
        </form>
      </section>
    </div>
  );
}

function WasteForm({
  masters,
  busy,
  onSubmit,
}: {
  masters: MasterCache;
  busy: boolean;
  onSubmit: (path: string, body: Row, msg: string) => Promise<void>;
}) {
  const ingMap = new Map(masters.ingredients.map((i) => [String(i.id), i]));
  const dishMap = new Map(masters.dishes.map((d) => [String(d.id), String(d.name)]));
  const outMap = new Map(masters.outlets.map((o) => [String(o.id), String(o.name)]));
  const openBatches = masters.batches.filter((b) => !b.closed_at);

  const [stage, setStage] = useState<"raw" | "prepared">("raw");
  const [lotId, setLotId] = useState(String(masters.lots[0]?.id ?? ""));
  const [batchId, setBatchId] = useState(String(openBatches[0]?.id ?? ""));
  const [qty, setQty] = useState("15");
  const [reason, setReason] = useState("spoilage");

  return (
    <section className="surface-card">
      <h2>Log Food Waste Incident</h2>
      <Tabs
        values={["raw", "prepared"]}
        value={stage}
        change={(v) => {
          setStage(v as "raw" | "prepared");
          setReason(v === "raw" ? "spoilage" : "surplus");
        }}
        labels={{ raw: "Raw Ingredient Disposal", prepared: "Prepared Batch Waste" }}
      />
      {stage === "prepared" && openBatches.length === 0 ? (
        <p className="empty-state">No open kitchen preparation batches available for waste allocation.</p>
      ) : (
        <form
          className="ops-form"
          onSubmit={(e) => {
            e.preventDefault();
            const body: Row =
              stage === "raw"
                ? { stage: "raw", lot_id: Number(lotId), qty, reason }
                : { stage: "prepared", batch_id: Number(batchId || openBatches[0].id), qty: Number(qty), reason };
            void onSubmit("waste", body, "Waste incident recorded");
          }}
        >
          <div className="form-grid">
            {stage === "raw" ? (
              <label className="field-control">
                <span>Ingredient Lot</span>
                <select value={lotId} onChange={(e) => setLotId(e.target.value)} required>
                  {masters.lots.slice(0, 80).map((l) => (
                    <option key={String(l.id)} value={String(l.id)}>
                      {outMap.get(String(l.outlet_id))} · {String(ingMap.get(String(l.ingredient_id))?.name)} · Exp{" "}
                      {String(l.expiry_date)}
                    </option>
                  ))}
                </select>
              </label>
            ) : (
              <label className="field-control">
                <span>Open Prep Batch</span>
                <select value={batchId || String(openBatches[0]?.id ?? "")} onChange={(e) => setBatchId(e.target.value)} required>
                  {openBatches.map((b) => (
                    <option key={String(b.id)} value={String(b.id)}>
                      {outMap.get(String(b.outlet_id))} · {dishMap.get(String(b.dish_id))} ({String(b.prepared_portions)} portions)
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label className="field-control">
              <span>{stage === "raw" ? "Quantity (base unit)" : "Portions Discarded"}</span>
              <input type="number" step={stage === "raw" ? "0.01" : "1"} min={1} value={qty} onChange={(e) => setQty(e.target.value)} required />
            </label>
            <label className="field-control">
              <span>Waste Cause</span>
              <select value={reason} onChange={(e) => setReason(e.target.value)}>
                {stage === "raw" ? (
                  <>
                    <option value="spoilage">Spoilage</option>
                    <option value="damage">Storage Damage</option>
                    <option value="preparation">Prep Trim Loss</option>
                  </>
                ) : (
                  <>
                    <option value="surplus">End-of-Day Surplus</option>
                    <option value="spoilage">Spoilage</option>
                    <option value="damage">Quality / Damage</option>
                  </>
                )}
              </select>
            </label>
          </div>
          <button type="submit" className="btn-primary" disabled={busy}>
            Record Waste Incident
          </button>
        </form>
      )}
    </section>
  );
}

function CateringExpenseForms({
  masters,
  busy,
  onSubmit,
}: {
  masters: MasterCache;
  busy: boolean;
  onSubmit: (path: string, body: Row, msg: string) => Promise<void>;
}) {
  const { client } = useWorkspace();
  const [outletId, setOutletId] = useState(String(masters.outlets[0]?.id ?? "1"));
  const [eventType, setEventType] = useState("wedding");
  const [guests, setGuests] = useState("80");
  const [serviceDate, setServiceDate] = useState(client.scope.coverage[1]);
  const [quote, setQuote] = useState("95000");
  const [dishId, setDishId] = useState(String(masters.dishes[0]?.id ?? "1"));
  const [portions, setPortions] = useState("80");

  const [expOutlet, setExpOutlet] = useState(String(masters.outlets[0]?.id ?? "1"));
  const [expKind, setExpKind] = useState("utilities");
  const [expEvent, setExpEvent] = useState("");
  const [expAmount, setExpAmount] = useState("4500");

  const actionableEvents = masters.events.filter(
    (e) => e.status === "booked" || e.status === "confirmed",
  );
  const [manageId, setManageId] = useState(String(actionableEvents[0]?.id ?? ""));
  const [manageAction, setManageAction] = useState("confirm");

  return (
    <div className="overview-split">
      <section className="surface-card">
        <h2>Book Catering Event</h2>
        <form
          className="ops-form"
          onSubmit={(e) => {
            e.preventDefault();
            void onSubmit(
              "events",
              {
                outlet_id: Number(outletId),
                event_type: eventType,
                expected_guests: Number(guests),
                service_date: serviceDate,
                quote: quote || null,
                menu: [{ dish_id: Number(dishId), planned_portions: Number(portions) }],
              },
              "Catering event booked",
            );
          }}
        >
          <div className="form-grid">
            <label className="field-control">
              <span>Kitchen</span>
              <select value={outletId} onChange={(e) => setOutletId(e.target.value)}>
                {masters.outlets.map((o) => (
                  <option key={String(o.id)} value={String(o.id)}>
                    {String(o.name)}
                  </option>
                ))}
              </select>
            </label>
            <label className="field-control">
              <span>Event Type</span>
              <select value={eventType} onChange={(e) => setEventType(e.target.value)}>
                <option value="wedding">Wedding</option>
                <option value="reception">Reception</option>
                <option value="office">Corporate / Office</option>
                <option value="birthday">Birthday</option>
              </select>
            </label>
            <label className="field-control">
              <span>Expected Guests</span>
              <input type="number" min={1} max={5000} value={guests} onChange={(e) => setGuests(e.target.value)} required />
            </label>
            <label className="field-control">
              <span>Service Date</span>
              <input type="date" min={client.scope.coverage[1]} value={serviceDate} onChange={(e) => setServiceDate(e.target.value)} required />
            </label>
            <label className="field-control">
              <span>Estimated Quote (INR)</span>
              <input type="number" step="0.01" min={0} value={quote} onChange={(e) => setQuote(e.target.value)} />
            </label>
            <label className="field-control">
              <span>Primary Menu Dish</span>
              <select value={dishId} onChange={(e) => setDishId(e.target.value)}>
                {masters.dishes.map((d) => (
                  <option key={String(d.id)} value={String(d.id)}>
                    {String(d.name)}
                  </option>
                ))}
              </select>
            </label>
            <label className="field-control">
              <span>Planned Portions</span>
              <input type="number" min={1} value={portions} onChange={(e) => setPortions(e.target.value)} required />
            </label>
          </div>
          <button type="submit" className="btn-primary" disabled={busy}>
            Create Booking
          </button>
        </form>
      </section>

      <section className="surface-card">
        <h2>Record Operating or Event Expense</h2>
        <form
          className="ops-form"
          onSubmit={(e) => {
            e.preventDefault();
            const isDirect = expKind === "transport" || expKind === "other_direct";
            void onSubmit(
              "expenses",
              {
                outlet_id: Number(expOutlet),
                event_id: isDirect && expEvent ? Number(expEvent) : null,
                kind: expKind,
                amount: expAmount,
              },
              "Expense posted to ledger",
            );
          }}
        >
          <div className="form-grid">
            <label className="field-control">
              <span>Kitchen</span>
              <select value={expOutlet} onChange={(e) => setExpOutlet(e.target.value)}>
                {masters.outlets.map((o) => (
                  <option key={String(o.id)} value={String(o.id)}>
                    {String(o.name)}
                  </option>
                ))}
              </select>
            </label>
            <label className="field-control">
              <span>Expense Category</span>
              <select value={expKind} onChange={(e) => setExpKind(e.target.value)}>
                <option value="labour">Labour</option>
                <option value="utilities">Utilities</option>
                <option value="rent">Rent</option>
                <option value="other_overhead">Other Overhead</option>
                <option value="transport">Event Transport (Direct)</option>
                <option value="other_direct">Event Other Direct</option>
              </select>
            </label>
            {(expKind === "transport" || expKind === "other_direct") && (
              <label className="field-control">
                <span>Linked Event</span>
                <select value={expEvent} onChange={(e) => setExpEvent(e.target.value)} required>
                  <option value="">Select catering event</option>
                  {masters.events.map((ev) => (
                    <option key={String(ev.id)} value={String(ev.id)}>
                      #{String(ev.id)} · {label(String(ev.event_type))} ({String(ev.service_date)})
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label className="field-control">
              <span>Amount (INR)</span>
              <input type="number" step="0.01" min={1} value={expAmount} onChange={(e) => setExpAmount(e.target.value)} required />
            </label>
          </div>
          <button type="submit" className="btn-primary" disabled={busy}>
            Post Expense
          </button>
        </form>

        {actionableEvents.length > 0 && (
          <div className="divider-top">
            <h3 className="subhead">Update Booking Status</h3>
            <form
              className="form-grid"
              onSubmit={(e) => {
                e.preventDefault();
                const id = manageId || String(actionableEvents[0].id);
                void onSubmit(`events/${id}`, { action: manageAction }, `Event ${manageAction}ed`);
              }}
            >
              <label className="field-control">
                <span>Booked / Confirmed Event</span>
                <select value={manageId || String(actionableEvents[0].id)} onChange={(e) => setManageId(e.target.value)}>
                  {actionableEvents.map((ev) => (
                    <option key={String(ev.id)} value={String(ev.id)}>
                      #{String(ev.id)} · {label(String(ev.event_type))} ({String(ev.service_date)})
                    </option>
                  ))}
                </select>
              </label>
              <label className="field-control">
                <span>Action</span>
                <select value={manageAction} onChange={(e) => setManageAction(e.target.value)}>
                  <option value="confirm">Confirm &amp; Reserve Stock</option>
                  <option value="cancel">Cancel Booking</option>
                </select>
              </label>
              <button type="submit" className="btn-secondary" disabled={busy}>
                Apply Status Change
              </button>
            </form>
          </div>
        )}
      </section>
    </div>
  );
}

function CatalogueForms({
  masters,
  busy,
  onSubmit,
}: {
  masters: MasterCache;
  busy: boolean;
  onSubmit: (path: string, body: Row, msg: string) => Promise<void>;
}) {
  const [custCode, setCustCode] = useState("");
  const [supCode, setSupCode] = useState("");
  const [ingName, setIngName] = useState("");
  const [ingUnit, setIngUnit] = useState(String(masters.units[0]?.id ?? "1"));

  const [newDishName, setNewDishName] = useState("");
  const [newDishCat, setNewDishCat] = useState(String(masters.categories[0]?.id ?? "1"));
  const [newDishPrice, setNewDishPrice] = useState("420");
  const [newDishIng, setNewDishIng] = useState(String(masters.ingredients[0]?.id ?? "1"));
  const [newDishQty, setNewDishQty] = useState("150");

  const [editDishId, setEditDishId] = useState(String(masters.dishes[0]?.id ?? "1"));
  const initialPrice = masters.dishes[0]?.unit_price;
  const [editPrice, setEditPrice] = useState(
    initialPrice != null && Number.isFinite(Number(initialPrice))
      ? String(Number(initialPrice))
      : "550",
  );

  const ingUnitById = new Map(masters.ingredients.map((i) => [String(i.id), i.unit_id]));

  return (
    <div className="overview-split">
      <section className="surface-card">
        <h2>Add or Update Menu Item</h2>
        <form
          className="ops-form"
          onSubmit={(e) => {
            e.preventDefault();
            void onSubmit(
              "dishes",
              {
                name: newDishName.trim(),
                category_id: Number(newDishCat),
                unit_price: newDishPrice,
                yield_portions: 1,
                parts: [
                  {
                    ingredient_id: Number(newDishIng),
                    unit_id: Number(ingUnitById.get(newDishIng) ?? 1),
                    input_qty: newDishQty,
                  },
                ],
              },
              `Added dish "${newDishName.trim()}"`,
            );
          }}
        >
          <div className="form-grid">
            <label className="field-control">
              <span>New Dish Name</span>
              <input type="text" required maxLength={48} value={newDishName} onChange={(e) => setNewDishName(e.target.value)} placeholder="e.g. Kashmiri Shufta" />
            </label>
            <label className="field-control">
              <span>Category</span>
              <select value={newDishCat} onChange={(e) => setNewDishCat(e.target.value)}>
                {masters.categories.map((cat) => (
                  <option key={String(cat.id)} value={String(cat.id)}>
                    {String(cat.name)}
                  </option>
                ))}
              </select>
            </label>
            <label className="field-control">
              <span>Selling Price (INR)</span>
              <input type="number" step="0.01" min={1} value={newDishPrice} onChange={(e) => setNewDishPrice(e.target.value)} required />
            </label>
            <label className="field-control">
              <span>Primary Recipe Ingredient</span>
              <select value={newDishIng} onChange={(e) => setNewDishIng(e.target.value)}>
                {masters.ingredients.map((ing) => (
                  <option key={String(ing.id)} value={String(ing.id)}>
                    {String(ing.name)}
                  </option>
                ))}
              </select>
            </label>
            <label className="field-control">
              <span>Recipe Qty / Portion</span>
              <input type="number" step="0.01" min={1} value={newDishQty} onChange={(e) => setNewDishQty(e.target.value)} required />
            </label>
          </div>
          <button type="submit" className="btn-primary" disabled={busy}>
            Add Menu Item
          </button>
        </form>

        <div className="divider-top">
          <h3 className="subhead">Update Existing Dish Price</h3>
          <form
            className="form-grid"
            onSubmit={(e) => {
              e.preventDefault();
              void onSubmit(`dishes/${editDishId}`, { unit_price: editPrice }, "Menu price updated");
            }}
          >
            <label className="field-control">
              <span>Menu Item</span>
              <select
                value={editDishId}
                onChange={(e) => {
                  setEditDishId(e.target.value);
                  const found = masters.dishes.find((d) => String(d.id) === e.target.value);
                  if (found) setEditPrice(String(found.unit_price ?? ""));
                }}
              >
                {masters.dishes.map((d) => (
                  <option key={String(d.id)} value={String(d.id)}>
                    {String(d.name)} ({format(d.unit_price, "INR")})
                  </option>
                ))}
              </select>
            </label>
            <label className="field-control">
              <span>New Selling Price (INR)</span>
              <input type="number" step="0.01" min={1} value={editPrice} onChange={(e) => setEditPrice(e.target.value)} required />
            </label>
            <button type="submit" className="btn-secondary" disabled={busy}>
              Update Price
            </button>
          </form>
        </div>
      </section>

      <section className="surface-card">
        <h2>Customers, Suppliers &amp; Ingredients</h2>
        <form
          className="ops-form"
          onSubmit={(e) => {
            e.preventDefault();
            void onSubmit("customers", { pseudonym: custCode.trim() }, `Customer ${custCode.trim()} added`);
            setCustCode("");
          }}
        >
          <div className="form-grid">
            <label className="field-control">
              <span>Customer Identifier (Pseudonym)</span>
              <input type="text" required maxLength={48} value={custCode} onChange={(e) => setCustCode(e.target.value)} placeholder="e.g. C01501" />
            </label>
          </div>
          <button type="submit" className="btn-primary btn-sm" disabled={busy}>
            Add Customer
          </button>
        </form>

        <div className="divider-top">
          <form
            className="ops-form"
            onSubmit={(e) => {
              e.preventDefault();
              void onSubmit("suppliers", { code: supCode.trim() }, `Supplier ${supCode.trim()} added`);
              setSupCode("");
            }}
          >
            <div className="form-grid">
              <label className="field-control">
                <span>New Supplier Code</span>
                <input type="text" required maxLength={48} value={supCode} onChange={(e) => setSupCode(e.target.value)} placeholder="e.g. SUP-KASHMIR-DAIRY" />
              </label>
            </div>
            <button type="submit" className="btn-secondary btn-sm" disabled={busy}>
              Add Supplier
            </button>
          </form>
        </div>

        <div className="divider-top">
          <form
            className="ops-form"
            onSubmit={(e) => {
              e.preventDefault();
              void onSubmit(
                "ingredients",
                { name: ingName.trim(), unit_id: Number(ingUnit) },
                `Ingredient ${ingName.trim()} added`,
              );
              setIngName("");
            }}
          >
            <div className="form-grid">
              <label className="field-control">
                <span>New Ingredient Name</span>
                <input type="text" required maxLength={48} value={ingName} onChange={(e) => setIngName(e.target.value)} placeholder="e.g. Dry Apricots" />
              </label>
              <label className="field-control">
                <span>Unit</span>
                <select value={ingUnit} onChange={(e) => setIngUnit(e.target.value)}>
                  {masters.units.map((u) => (
                    <option key={String(u.id)} value={String(u.id)}>
                      {String(u.symbol)}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <button type="submit" className="btn-secondary btn-sm" disabled={busy}>
              Add Ingredient
            </button>
          </form>
        </div>
      </section>
    </div>
  );
}

function ImportExportPanel({ onCommitted }: { onCommitted: (msg: string) => void }) {
  const { client } = useWorkspace();
  const [csvContent, setCsvContent] = useState("");
  const [result, setResult] = useState<Row | null>(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleFile(file: File | undefined) {
    if (!file) return;
    setErr("");
    setResult(null);
    if (file.name.toLowerCase().endsWith(".csv")) {
      setCsvContent(await file.text());
    } else {
      setErr("Upload a UTF-8 CSV file with columns: outlet_id,incurred_on,kind,amount");
    }
  }

  async function runImport(commit: boolean) {
    if (!csvContent.trim() || busy) return;
    setBusy(true);
    setErr("");
    try {
      const res = await client.send<Row>(
        `imports/expenses?commit=${commit}`,
        csvContent,
        commit ? crypto.randomUUID() : undefined,
        "POST",
      );
      setResult(res);
      if (commit && res.committed) {
        onCommitted(`Imported ${String(res.accepted)} expense records · Revision ${String(res.revision)}`);
      }
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="overview-split">
      <section className="surface-card">
        <h2>Import Expense Batch (CSV)</h2>
        <p className="muted">
          <code>outlet_id, incurred_on, kind, amount</code>
        </p>
        <div className="ops-form">
          <label className="field-control">
            <span>Select CSV File</span>
            <input type="file" accept=".csv" onChange={(e) => void handleFile(e.target.files?.[0])} />
          </label>
          <label className="field-control">
            <span>Or Paste CSV Rows</span>
            <textarea
              rows={4}
              value={csvContent}
              onChange={(e) => setCsvContent(e.target.value)}
              placeholder={"outlet_id,incurred_on,kind,amount\n1,2026-11-30,utilities,3200.00"}
            />
          </label>
          <div className="pager-buttons">
            <button type="button" className="btn-secondary" disabled={busy || !csvContent.trim()} onClick={() => void runImport(false)}>
              Validate Preview
            </button>
            <button type="button" className="btn-primary" disabled={busy || !csvContent.trim()} onClick={() => void runImport(true)}>
              Commit Valid Rows
            </button>
          </div>
          {err && (
            <div className="alert-banner" role="alert">
              {err}
            </div>
          )}
          {result && (
            <div className="notice-banner" role="status">
              Read {String(result.rows_read)} · Accepted {String(result.accepted)} · Rejected{" "}
              {String(result.rejected)} · {result.committed ? "Committed" : "Preview only"}
            </div>
          )}
        </div>
      </section>

      <section className="surface-card">
        <h2>Live Excel Snapshot Export</h2>
        <button type="button" className="btn-primary" onClick={() => void client.downloadWorkbook()}>
          <FileSpreadsheet size={16} /> Download Live Snapshot (.xlsx)
        </button>
      </section>
    </div>
  );
}

function RegisterBrowser() {
  const { client } = useWorkspace();
  const [table, setTable] = useState("sales-order");
  return (
    <section className="surface-card">
      <div className="card-header-row">
        <h2>Workspace Record Explorer</h2>
        <label className="field-control">
          <span>Record Ledger</span>
          <select value={table} onChange={(e) => setTable(e.target.value)}>
            <option value="sales-order">Sales Orders</option>
            <option value="dish">Menu Items</option>
            <option value="customer">Customers</option>
            <option value="event">Catering Events</option>
            <option value="purchase">Purchase Orders</option>
            <option value="stock-lot">Stock Lots</option>
            <option value="waste">Waste Incidents</option>
            <option value="expense">Operating Expenses</option>
            <option value="supplier">Suppliers</option>
          </select>
        </label>
      </div>
      <Records
        key={table + client.scope.revision}
        path={`records/${table}`}
        params={{ sort: "-id" }}
        hiddenColumns={["outlet_id", "customer_id", "event_id", "policy_id", "movement_id"]}
      />
    </section>
  );
}
