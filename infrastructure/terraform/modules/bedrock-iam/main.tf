# Permission for the app to use our two AI models, and nothing else in Bedrock.

# Looks up our AWS account number, so we do not type it in the code.
data "aws_caller_identity" "current" {}

locals {
  # The app calls Nova through this US profile, which picks a region with space.
  text_profile_arn = "arn:aws:bedrock:${var.aws_region}:${data.aws_caller_identity.current.account_id}:inference-profile/us.${var.text_model}"
}

data "aws_iam_policy_document" "app" {
  # Titan: turns a question into numbers.
  statement {
    actions   = ["bedrock:InvokeModel"]
    resources = ["arn:aws:bedrock:${var.aws_region}::foundation-model/${var.embedding_model}"]
  }

  # Nova: the US profile that our app calls.
  statement {
    actions   = ["bedrock:InvokeModel"]
    resources = [local.text_profile_arn]
  }

  # Nova itself, in each region the profile can pick.
  statement {
    actions = ["bedrock:InvokeModel"]
    resources = [
      for region in var.text_model_regions :
      "arn:aws:bedrock:${region}::foundation-model/${var.text_model}"
    ]

    # Only when the call comes through our US profile.
    condition {
      test     = "StringEquals"
      variable = "bedrock:InferenceProfileArn"
      values   = [local.text_profile_arn]
    }
  }
}

# Attach this to the ECS task role, which is what the app runs as.
resource "aws_iam_policy" "app" {
  name        = "${var.name_prefix}-app-bedrock"
  description = "Lets the app use only our two AI models"
  policy      = data.aws_iam_policy_document.app.json
}