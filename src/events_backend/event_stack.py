"""AWS CDK stack for the event backend service."""

from __future__ import annotations

from pathlib import Path

from aws_cdk import CfnOutput, Duration, Expiration, Stack
from aws_cdk import aws_appsync as appsync
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_lambda as lambda_
from constructs import Construct


class EventsBackendStack(Stack):
    """Provision the GraphQL API, resolver Lambda, and event data store."""

    def __init__(self, scope: Construct, construct_id: str, **kwargs: object) -> None:
        super().__init__(scope, construct_id, **kwargs)

        events_table = dynamodb.Table(
            self,
            "EventsTable",
            table_name="events",
            partition_key=dynamodb.Attribute(name="id", type=dynamodb.AttributeType.STRING),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            point_in_time_recovery=True,
        )
        events_table.add_global_secondary_index(
            index_name="type-startDate-index",
            partition_key=dynamodb.Attribute(
                name="type", type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="startDate", type=dynamodb.AttributeType.STRING
            ),
        )

        resolver_function = lambda_.Function(
            self,
            "EventsResolverFunction",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="events_handler.lambda_handler",
            code=lambda_.Code.from_asset(str(_resolvers_dir())),
            timeout=Duration.seconds(10),
            environment={"EVENTS_TABLE_NAME": events_table.table_name},
        )
        events_table.grant_read_write_data(resolver_function)

        api = appsync.GraphqlApi(
            self,
            "EventsApi",
            name="events-backend-service",
            schema=appsync.SchemaFile.from_asset(str(_schema_path())),
            authorization_config=appsync.AuthorizationConfig(
                default_authorization=appsync.AuthorizationMode(
                    authorization_type=appsync.AuthorizationType.API_KEY,
                    api_key_config=appsync.ApiKeyConfig(
                        expires=Expiration.after(Duration.days(365))
                    ),
                )
            ),
            xray_enabled=True,
        )

        data_source = api.add_lambda_data_source(
            "EventsLambdaDataSource", resolver_function
        )
        data_source.create_resolver("ListEventsResolver", type_name="Query", field_name="listEvents")
        data_source.create_resolver(
            "QueryEventsByDateResolver",
            type_name="Query",
            field_name="queryEventsByDate",
        )
        data_source.create_resolver("GetEventResolver", type_name="Query", field_name="getEvent")
        data_source.create_resolver(
            "CreateEventResolver", type_name="Mutation", field_name="createEvent"
        )

        CfnOutput(self, "GraphqlUrl", value=api.graphql_url)
        CfnOutput(self, "GraphqlApiKey", value=api.api_key or "")
        CfnOutput(self, "EventsTableName", value=events_table.table_name)


def _schema_path() -> Path:
    return Path(__file__).resolve().parent / "graphql" / "schema.graphql"


def _resolvers_dir() -> Path:
    return Path(__file__).resolve().parent / "resolvers"