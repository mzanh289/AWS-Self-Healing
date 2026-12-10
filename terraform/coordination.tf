resource "aws_dynamodb_table" "incident_coordination" {
  name         = local.coordination_table_name
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "incident_id"

  attribute {
    name = "incident_id"
    type = "S"
  }

  ttl {
    attribute_name = "expires_at"
    enabled        = true
  }

  server_side_encryption {
    enabled = true
  }

  tags = merge(local.common_tags, { Purpose = "incident-coordination-lease" })

  # Deleting this table while the automation is active would discard leases and
  # unresolved PR-create markers, potentially enabling duplicate side effects.
  lifecycle {
    prevent_destroy = true
  }
}
