import { useState } from "react";
import { api } from "../services/api";
import "./AssignmentControls.css";

type RepresentativeOption = {
  id: number;
  full_name: string;
  territory: string;
  match_score: number;
  available_capacity: number;
};

type HistoryRecord = {
  id: number;
  previous_representative_id: number | null;
  new_representative_id: number;
  changed_by: number;
  assignment_type: string;
  reason: string;
  match_score: number | string | null;
  created_at: string;
};

type HistoryResponse = {
  lead_id: number;
  company_name: string;
  current_representative_id: number;
  history: HistoryRecord[];
};

type Props = {
  token: string;
  leadId: number;
  disabled?: boolean;
  onChanged: () => void;
};

export default function AssignmentControls({
  token,
  leadId,
  disabled = false,
  onChanged
}: Props) {

  const [mode, setMode] =
    useState<"reassign" | "history" | null>(null);

  const [options, setOptions] =
    useState<RepresentativeOption[]>([]);

  const [history, setHistory] =
    useState<HistoryRecord[]>([]);

  const [selected, setSelected] = useState("");

  const [reason, setReason] = useState("");

  const [busy, setBusy] = useState(false);

  const [error, setError] = useState("");

  const [message, setMessage] = useState("");


  // Retrieve eligible representatives.

  async function openReassignment() {

    setMode("reassign");
    setBusy(true);
    setError("");
    setMessage("");
    setOptions([]);
    setSelected("");
    setReason("");

    try {

      const data = await api<RepresentativeOption[]>(
        `/assignment/reassign-options/${leadId}`,
        "GET",
        undefined,
        token
      );

      setOptions(data);

    } catch (err) {

      setError(
        err instanceof Error
          ? err.message
          : "Unable to retrieve representatives"
      );

    } finally {

      setBusy(false);

    }
  }


  // Confirm manager reassignment.

  async function confirmReassignment() {

    if (busy || disabled) return;

    if (!selected || reason.trim().length < 5) {

      setError(
        "Select a representative and enter a valid reason."
      );

      return;
    }

    setBusy(true);
    setError("");
    setMessage("");

    try {

      await api(
        `/assignment/reassign/${leadId}`,
        "POST",
        {
          representative_id: Number(selected),
          reason: reason.trim()
        },
        token
      );

      setMessage("Lead reassigned successfully.");

      setMode(null);

      setReason("");

      setSelected("");

      onChanged();

    } catch (err) {

      setError(
        err instanceof Error
          ? err.message
          : "Reassignment failed"
      );

    } finally {

      setBusy(false);

    }
  }


  // Retrieve actual assignment history.

  async function openHistory() {

    setMode("history");
    setBusy(true);
    setError("");
    setMessage("");
    setHistory([]);

    try {

      const data = await api<HistoryResponse>(
        `/assignment/history/${leadId}`,
        "GET",
        undefined,
        token
      );

      setHistory(data.history);

    } catch (err) {

      setError(
        err instanceof Error
          ? err.message
          : "Unable to load assignment history"
      );

    } finally {

      setBusy(false);

    }
  }


  return (

    <div className="assignment-controls">

      <div className="assignment-buttons">

        <button
          disabled={busy || disabled}
          onClick={openReassignment}
        >
          Reassign
        </button>

        <button
          disabled={busy || disabled}
          onClick={openHistory}
        >
          History
        </button>

      </div>

      {message && (
        <p className="assignment-success">
          {message}
        </p>
      )}

      {error && (
        <p className="assignment-error">
          {error}
        </p>
      )}

      {busy && <p>Processing...</p>}


      {mode === "reassign" && (

        <div className="assignment-panel">

          <h4>Reassign Lead</h4>

          {!busy && options.length === 0 && (
            <p>No eligible representatives available.</p>
          )}

          <label>
            Select representative
          </label>

          <select
            value={selected}
            disabled={busy || disabled}
            onChange={event =>
              setSelected(event.target.value)
            }
          >

            <option value="">
              Choose representative
            </option>

            {options.map(rep => (

              <option
                key={rep.id}
                value={rep.id}
              >
                {rep.full_name} -
                {rep.match_score}% match
              </option>

            ))}

          </select>

          {options
            .filter(rep =>
              rep.id === Number(selected)
            )
            .map(rep => (

              <div
                key={rep.id}
                className="assignment-summary"
              >

                <p>Territory: {rep.territory}</p>

                <p>
                  Match score: {rep.match_score}/100
                </p>

                <p>
                  Available capacity:
                  {" "}{rep.available_capacity}
                </p>

              </div>

            ))}

          <label>
            Reason for reassignment
          </label>

          <textarea
            value={reason}
            maxLength={500}
            disabled={busy || disabled}
            placeholder="Enter reassignment reason..."
            onChange={event =>
              setReason(event.target.value)
            }
          />

          <div className="assignment-buttons">

            <button
              disabled={
                busy ||
                disabled ||
                !selected ||
                reason.trim().length < 5
              }
              onClick={confirmReassignment}
            >
              Confirm reassignment
            </button>

            <button
              disabled={busy}
              onClick={() => setMode(null)}
            >
              Cancel
            </button>

          </div>

        </div>

      )}


      {mode === "history" && (

        <div className="assignment-panel">

          <div className="assignment-buttons">

            <h4>Assignment History</h4>

            <button
              disabled={busy}
              onClick={() => setMode(null)}
            >
              Close
            </button>

          </div>

          {!busy && history.length === 0 && (
            <p>No recorded assignment history.</p>
          )}

          {history.map(item => (

            <div
              key={item.id}
              className="assignment-history-item"
            >

              <strong>
                {item.assignment_type === "automatic"
                  ? "Automatic assignment"
                  : "Manager reassignment"}
              </strong>

              <p>
                Previous representative:
                {" "}
                {item.previous_representative_id
                  ?? "Unassigned"}
              </p>

              <p>
                New representative:
                {" "}{item.new_representative_id}
              </p>

              <p>Reason: {item.reason}</p>

              <p>
                Match score:
                {" "}{item.match_score ?? "Unknown"}
              </p>

              <p>Changed by user: {item.changed_by}</p>

              <small>
                {new Date(
                  item.created_at
                ).toLocaleString()}
              </small>

            </div>

          ))}

        </div>

      )}

    </div>
  );
}