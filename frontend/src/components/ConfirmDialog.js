export default function ConfirmDialog({
    isOpen,
    title,
    message,
    onConfirm,
    onCancel,
  }) {
    if (!isOpen) return null;
  
    return (
      <div
        style={{
          position: "fixed",
          inset: 0,
          background: "rgba(0,0,0,0.35)",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          zIndex: 1000,
          padding: "20px",
        }}
      >
        <div
          style={{
            background: "white",
            borderRadius: "12px",
            padding: "24px",
            width: "100%",
            maxWidth: "420px",
            boxShadow: "0 10px 30px rgba(0,0,0,0.2)",
          }}
        >
          <h3 style={{ marginTop: 0, marginBottom: "10px" }}>
            {title}
          </h3>
  
          <div style={{ color: "#555", marginBottom: "20px" }}>
            {message}
          </div>
  
          <div
            style={{
              display: "flex",
              justifyContent: "flex-end",
              gap: "10px",
            }}
          >
            <button
              onClick={onCancel}
              style={{
                padding: "10px 14px",
                borderRadius: "6px",
                border: "none",
                background: "#6c757d",
                color: "white",
                cursor: "pointer",
              }}
            >
              Cancel
            </button>
  
            <button
              onClick={onConfirm}
              style={{
                padding: "10px 14px",
                borderRadius: "6px",
                border: "none",
                background: "#dc3545",
                color: "white",
                cursor: "pointer",
              }}
            >
              Delete
            </button>
          </div>
        </div>
      </div>
    );
  }