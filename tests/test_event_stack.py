"""Template tests for the event backend CDK stack."""

from aws_cdk import App
from aws_cdk.assertions import Match, Template

from src.events_backend.event_stack import EventsBackendStack


def test_stack_creates_dynamodb_table_with_gsi() -> None:
    app = App()
    stack = EventsBackendStack(app, "TestEventsBackendStack")
    template = Template.from_stack(stack)

    template.has_resource_properties(
        "AWS::DynamoDB::Table",
        {
            "BillingMode": "PAY_PER_REQUEST",
            "KeySchema": [{"AttributeName": "id", "KeyType": "HASH"}],
            "GlobalSecondaryIndexes": [
                Match.object_like(
                    {
                        "IndexName": "type-startDate-index",
                        "KeySchema": [
                            {"AttributeName": "type", "KeyType": "HASH"},
                            {"AttributeName": "startDate", "KeyType": "RANGE"},
                        ],
                    }
                )
            ],
        },
    )


def test_stack_creates_lambda_and_appsync_resolvers() -> None:
    app = App()
    stack = EventsBackendStack(app, "TestEventsBackendStack")
    template = Template.from_stack(stack)

    template.resource_count_is("AWS::Lambda::Function", 1)
    template.resource_count_is("AWS::AppSync::Resolver", 4)
    template.has_resource_properties(
        "AWS::AppSync::GraphQLApi",
        {"AuthenticationType": "API_KEY", "XrayEnabled": True},
    )
    template.has_resource_properties(
        "AWS::Lambda::Function",
        {
            "Handler": "events_handler.lambda_handler",
            "Runtime": "python3.11",
            "Environment": {
                "Variables": {
                    "EVENTS_TABLE_NAME": {"Ref": Match.any_value()},
                }
            },
        },
    )