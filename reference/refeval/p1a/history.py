"""The canonical conversion from an entry of `history_to_record` to a `revocation_history` record."""


def history_record(entry, record_id, by, at):
    """A record that can be appended to `revocation_history`: the machine part of the entry (`approval_id`, `kind`) plus the
    three things only the caller knows: who records it (`by`), when (`at`, between the approval's grant and the evaluation
    time), and an identifier (`record_id`, unique). Nothing else is copied; the entry carries nothing but the machine part."""
    return {"record_id": record_id, "approval_id": entry["approval_id"], "kind": entry["kind"], "by": by, "at": at}
