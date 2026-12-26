import dataclasses
import sys
import unittest
from typing import Any, List, Optional, Union

import marshmallow
import marshmallow.fields

from marshmallow_dataclass import dataclass, field_for_schema

if sys.version_info >= (3, 9):
    from typing import Annotated
else:
    from typing_extensions import Annotated


class TestAnnotatedField(unittest.TestCase):
    def test_annotated_field(self):
        @dataclass
        class AnnotatedValue:
            value: Annotated[str, marshmallow.fields.Email]
            default_string: Annotated[
                Optional[str], marshmallow.fields.String(load_default="Default String")
            ] = None

        schema = AnnotatedValue.Schema()

        self.assertEqual(
            schema.load({"value": "test@test.com"}),
            AnnotatedValue(value="test@test.com", default_string="Default String"),
        )
        self.assertEqual(
            schema.load({"value": "test@test.com", "default_string": "override"}),
            AnnotatedValue(value="test@test.com", default_string="override"),
        )

        with self.assertRaises(marshmallow.exceptions.ValidationError):
            schema.load({"value": "notavalidemail"})

    def test_annotated_without_marshmallow_field(self):
        @dataclass
        class Inner:
            x: int

        @dataclasses.dataclass
        class PlainInner:
            y: str

        @dataclass
        class NonMarshmallowAnnotated:
            count: Annotated[int, "a count"]
            opt_count: Annotated[Optional[int], "an optional count"]
            inner_opt: Optional[Annotated[int, "optional around annotated"]]
            unhashable_meta: Annotated[int, {"description": "unhashable"}] = 0
            with_default: Annotated[str, "meta1", "meta2"] = "abc"
            items: Annotated[List[int], "list meta"] = dataclasses.field(
                default_factory=list
            )
            either: Annotated[Union[int, str], "union meta"] = 0
            anything: Annotated[Any, "any meta"] = None
            nested: Annotated[Inner, "nested meta"] = dataclasses.field(
                default_factory=lambda: Inner(x=1)
            )
            plain_nested: Annotated[Optional[PlainInner], "plain dataclass meta"] = None
            explicit: Annotated[str, "ignored"] = dataclasses.field(
                default="https://example.com",
                metadata={"marshmallow_field": marshmallow.fields.Url()},
            )

        schema = NonMarshmallowAnnotated.Schema()
        loaded = schema.load({"count": 3})
        self.assertEqual(
            loaded,
            NonMarshmallowAnnotated(
                count=3,
                unhashable_meta=0,
                opt_count=None,
                inner_opt=None,
                with_default="abc",
                items=[],
                either=0,
                anything=None,
                nested=Inner(x=1),
                plain_nested=None,
                explicit="https://example.com",
            ),
        )
        loaded_full = schema.load(
            {
                "count": 3,
                "unhashable_meta": 4,
                "opt_count": None,
                "inner_opt": 7,
                "with_default": "xyz",
                "items": [1, 2],
                "either": "hi",
                "anything": {"k": "v"},
                "nested": {"x": 9},
                "plain_nested": {"y": "ok"},
                "explicit": "https://example.org",
            }
        )
        self.assertEqual(loaded_full.unhashable_meta, 4)
        self.assertEqual(loaded_full.inner_opt, 7)
        self.assertEqual(loaded_full.items, [1, 2])
        self.assertEqual(loaded_full.either, "hi")
        self.assertEqual(loaded_full.nested, Inner(x=9))
        self.assertEqual(loaded_full.plain_nested, PlainInner(y="ok"))

        with self.assertRaises(marshmallow.exceptions.ValidationError):
            schema.load({"count": "not-an-int"})

        with self.assertRaises(marshmallow.exceptions.ValidationError):
            schema.load({"count": 3, "explicit": "not-a-url"})

    def test_annotated_optional_with_field_class(self):
        @dataclass
        class AnnotatedOptional:
            email: Annotated[Optional[str], marshmallow.fields.Email]
            outer_opt: Optional[Annotated[str, marshmallow.fields.Email]]
            required_opt: Annotated[
                Optional[str], marshmallow.fields.Email
            ] = dataclasses.field(metadata={"required": True})
            no_none_opt: Annotated[
                Optional[str], marshmallow.fields.Email
            ] = dataclasses.field(metadata={"allow_none": False})
            default_email: Annotated[
                Optional[str], marshmallow.fields.Email
            ] = "a@example.com"
            required_with_default: Annotated[
                Optional[str], marshmallow.fields.Email
            ] = dataclasses.field(
                default="req@example.com", metadata={"required": True}
            )
            falsy_default: Annotated[Optional[int], marshmallow.fields.Integer] = 0

        schema = AnnotatedOptional.Schema()
        self.assertIs(
            schema.fields["required_with_default"].load_default, marshmallow.missing
        )
        self.assertEqual(
            schema.fields["required_with_default"].dump_default, "req@example.com"
        )
        self.assertEqual(
            schema.load({"required_opt": None, "required_with_default": None}),
            AnnotatedOptional(
                email=None,
                outer_opt=None,
                default_email="a@example.com",
                required_opt=None,
                required_with_default=None,
                no_none_opt=None,
                falsy_default=0,
            ),
        )
        self.assertEqual(
            schema.load(
                {
                    "email": None,
                    "outer_opt": "c@example.com",
                    "required_opt": "b@example.com",
                    "required_with_default": "d@example.com",
                }
            ),
            AnnotatedOptional(
                email=None,
                outer_opt="c@example.com",
                default_email="a@example.com",
                required_opt="b@example.com",
                required_with_default="d@example.com",
                no_none_opt=None,
                falsy_default=0,
            ),
        )
        with self.assertRaises(marshmallow.exceptions.ValidationError):
            schema.load({})
        with self.assertRaises(marshmallow.exceptions.ValidationError):
            schema.load(
                {
                    "required_opt": None,
                    "required_with_default": None,
                    "no_none_opt": None,
                }
            )
        with self.assertRaises(marshmallow.exceptions.ValidationError):
            schema.load(
                {
                    "email": "bad-email",
                    "required_opt": None,
                    "required_with_default": None,
                }
            )

    @unittest.skipIf(sys.version_info < (3, 10), "No PEP604 support in py<310")
    def test_annotated_pep604_optional(self):
        @dataclass
        class Pep604Annotated:
            count: Annotated[int | None, "meta"]
            email: Annotated[str | None, marshmallow.fields.Email]
            outer_email: Annotated[str, marshmallow.fields.Email] | None

        schema = Pep604Annotated.Schema()
        self.assertEqual(
            schema.load({}), Pep604Annotated(count=None, email=None, outer_email=None)
        )
        self.assertEqual(
            schema.load({"count": None, "email": None, "outer_email": None}),
            Pep604Annotated(count=None, email=None, outer_email=None),
        )
        self.assertEqual(
            schema.load(
                {"count": 5, "email": "a@example.com", "outer_email": "b@example.com"}
            ),
            Pep604Annotated(
                count=5, email="a@example.com", outer_email="b@example.com"
            ),
        )
        with self.assertRaises(marshmallow.exceptions.ValidationError):
            schema.load({"email": "not-an-email"})

    def test_annotated_inside_union(self):
        @dataclass
        class UnionWithAnnotated:
            value: Union[Annotated[int, "meta"], str]

        schema = UnionWithAnnotated.Schema()
        self.assertEqual(schema.load({"value": 42}), UnionWithAnnotated(value=42))
        self.assertEqual(schema.load({"value": "hi"}), UnionWithAnnotated(value="hi"))
        self.assertEqual(schema.dump(UnionWithAnnotated(value=42)), {"value": 42})

    def test_annotated_multiple_field_annotations_warns(self):
        with self.assertWarns(UserWarning):
            field = field_for_schema(
                Annotated[str, marshmallow.fields.Url, marshmallow.fields.Email]
            )
        self.assertIsInstance(field, marshmallow.fields.Email)

    def test_annotated_field_for_schema_optional_equivalence(self):
        opt_field = field_for_schema(Optional[int])
        ann_field = field_for_schema(Annotated[Optional[int], "meta"])
        self.assertIs(type(ann_field), type(opt_field))
        self.assertEqual(ann_field.required, opt_field.required)
        self.assertEqual(ann_field.allow_none, opt_field.allow_none)
        self.assertEqual(ann_field.load_default, opt_field.load_default)
        self.assertEqual(ann_field.dump_default, opt_field.dump_default)

    def test_annotated_recursive_forward_reference_and_base_schema(self):
        class CustomType:
            pass

        class CustomField(marshmallow.fields.Field):
            pass

        class CustomBaseSchema(marshmallow.Schema):
            TYPE_MAPPING = {CustomType: CustomField}

        @dataclass(base_schema=CustomBaseSchema)
        class Node:
            custom: Annotated[CustomType, "meta"]
            child: Annotated[Optional["Node"], "recursive meta"]

        schema = Node.Schema()
        self.assertIsInstance(schema.fields["custom"], CustomField)
        sentinel = CustomType()
        loaded = schema.load({"custom": sentinel, "child": {"custom": sentinel}})
        self.assertEqual(
            loaded, Node(custom=sentinel, child=Node(custom=sentinel, child=None))
        )

    def test_annotated_alias_in_base_schema_type_mapping(self):
        SpecialStr = Annotated[str, "special"]

        class SpecialField(marshmallow.fields.String):
            pass

        class SpecialBaseSchema(marshmallow.Schema):
            TYPE_MAPPING = {SpecialStr: SpecialField}

        @dataclass(base_schema=SpecialBaseSchema)
        class Record:
            direct: SpecialStr
            optional: Optional[SpecialStr]
            with_default: SpecialStr = "fallback"

        schema = Record.Schema()
        self.assertIsInstance(schema.fields["direct"], SpecialField)
        self.assertTrue(schema.fields["direct"].required)
        self.assertIsInstance(schema.fields["optional"], SpecialField)
        self.assertFalse(schema.fields["optional"].required)
        self.assertTrue(schema.fields["optional"].allow_none)
        self.assertIsInstance(schema.fields["with_default"], SpecialField)
        self.assertEqual(
            schema.load({"direct": "ok"}),
            Record(direct="ok", optional=None, with_default="fallback"),
        )
        self.assertEqual(
            schema.load({"direct": "ok", "optional": "opt", "with_default": "custom"}),
            Record(direct="ok", optional="opt", with_default="custom"),
        )
