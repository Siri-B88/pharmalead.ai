import { useEffect, useState } from "react";
import { Bell, Check, CheckCheck } from "lucide-react";
import { api } from "../services/api";
import "./NotificationBell.css";


type NotificationItem = {
  id: number;
  lead_id: number;
  type: string;
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
};


type NotificationResponse = {
  unread_count: number;
  notifications: NotificationItem[];
};


export default function NotificationBell({
  token
}: {
  token: string;
}) {

  const [open, setOpen] = useState(false);

  const [notifications, setNotifications] =
    useState<NotificationItem[]>([]);

  const [unreadCount, setUnreadCount] = useState(0);

  const [error, setError] = useState("");

  const [busy, setBusy] = useState(false);

  const [loading, setLoading] = useState(true);

  const [refresh, setRefresh] = useState(0);


  // Automatically retrieve notifications.

  useEffect(() => {

    const controller = new AbortController();

    let timer: number | undefined;

    async function loadNotifications() {

      try {

        const data = await api<NotificationResponse>(
          "/notifications/?skip=0&limit=50",
          "GET",
          undefined,
          token,
          controller.signal
        );

        if (controller.signal.aborted) return;

        setNotifications(data.notifications);

        setUnreadCount(data.unread_count);

        setError("");

      } catch (err) {

        if (controller.signal.aborted) return;

        setError(
          err instanceof Error
            ? err.message
            : "Unable to load notifications"
        );

        if (
          typeof err === "object" &&
          err !== null &&
          "status" in err &&
          (err.status === 401 || err.status === 403)
        ) {
          setLoading(false);
          return;
        }

      }

      if (!controller.signal.aborted) {

        setLoading(false);

        timer = window.setTimeout(
          loadNotifications,
          10000
        );

      }
    }

    loadNotifications();

    return () => {

      controller.abort();

      window.clearTimeout(timer);

    };

  }, [token, refresh]);


  // Mark one notification as read.

  async function markRead(id: number) {

    if (busy) return;

    setBusy(true);

    try {

      await api(
        `/notifications/${id}/read`,
        "PATCH",
        undefined,
        token
      );

      setRefresh(value => value + 1);

    } catch (err) {

      setError(
        err instanceof Error
          ? err.message
          : "Unable to update notification"
      );

    } finally {

      setBusy(false);

    }
  }


  // Mark all notifications as read.

  async function markAllRead() {

    if (busy) return;

    setBusy(true);

    try {

      await api(
        "/notifications/read-all",
        "POST",
        undefined,
        token
      );

      setRefresh(value => value + 1);

    } catch (err) {

      setError(
        err instanceof Error
          ? err.message
          : "Unable to update notifications"
      );

    } finally {

      setBusy(false);

    }
  }


  return (

    <div className="notification-container">

      <button
        className="notification-bell"
        onClick={() => setOpen(value => !value)}
        aria-label={`Notifications, ${unreadCount} unread`}
        aria-expanded={open}
      >

        <Bell size={23} />

        {unreadCount > 0 && (

          <span className="notification-count">
            {unreadCount > 99 ? "99+" : unreadCount}
          </span>

        )}

      </button>


      {open && (

        <section className="notification-panel">

          <div className="notification-header">

            <h3>Notifications</h3>

            <button
              disabled={busy || unreadCount === 0}
              onClick={markAllRead}
            >
              <CheckCheck size={16} />
              Mark all as read
            </button>

          </div>

          {error && (
            <p className="notification-error">
              {error}
            </p>
          )}

          <div className="notification-list">

            {loading && <p>Loading notifications...</p>}

            {!loading &&
              !error &&
              notifications.length === 0 && (
                <p>No notifications yet.</p>
            )}

            {notifications.map(item => (

              <article
                key={item.id}
                className={
                  `notification-item ${
                    item.is_read ? "" : "unread"
                  }`
                }
              >

                <div className="notification-title">

                  <strong>{item.title}</strong>

                  {!item.is_read && (
                    <span className="unread-dot" />
                  )}

                </div>

                <p>{item.message}</p>

                <small>
                  {new Date(
                    item.created_at
                  ).toLocaleString()}
                </small>

                {!item.is_read && (

                  <button
                    disabled={busy}
                    onClick={() => markRead(item.id)}
                  >
                    <Check size={15} />
                    Mark as read
                  </button>

                )}

              </article>

            ))}

          </div>

        </section>

      )}

    </div>
  );
}