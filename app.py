"""CDK entrypoint for the event backend service."""

from aws_cdk import App

from src.events_backend.event_stack import EventsBackendStack


app = App()
EventsBackendStack(app, "EventsBackendStack")
app.synth()