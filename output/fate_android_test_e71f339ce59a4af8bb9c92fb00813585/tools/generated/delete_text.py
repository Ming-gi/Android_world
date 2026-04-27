def delete_text(ctx, **kwargs):
  mode = kwargs.get("mode", "clear_all")
  target = ctx.first_editable_index()
  action = {"action_type": "delete"}
  if target is not None:
    action["index"] = target
  if mode == "delete_n_chars":
    action["delete_count"] = int(kwargs.get("n_chars", 1))
  else:
    action["clear_text"] = True
  return [action]
