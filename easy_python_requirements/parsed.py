
import inspect

from easy_python_requirements import config
from easy_python_requirements.exceptions import MultipleStringError
from easy_python_requirements.util import (
    trim, get_type, get_functions, get_relative_path,
)
from easy_python_requirements.test_info import (
    info_line_status,
)


class Parsed:
    """
    The class that represents a parsed object.

    Args:
        obj (object): Could be of type [class, function]

    Attributes:
        description (str): The test description provided in the docstring
        test_id (int): The unique ID that this test has
        time_stamp (datetime): The time when this requirement was originally created
        children (list): List of objects that are children of this object.
            For example, a class could have several functions within it.
            Functions could even have functions within it.

    Functions:
        to_json: Serialize the object to JSON
        to_yaml: Serialize the object to YAML
        to_markdown: Serialize the object to a markdown document
    """

    def __init__(self, obj):
        self.obj = obj
        self.obj_type = get_type(obj)
        self.obj_docstring = obj.__doc__
        self.description = ''
        self.test_info = TestInfo({})
        self.children = {}

    def parse(self):
        obj_dict = parse_doc(self.obj_docstring)

        self.description = obj_dict.pop('description', None)
        self.requires_update = obj_dict.pop('requires_update', True)
        self.test_info = TestInfo(obj_dict.pop('test_info', {'requires_update': True}))

        # Handle differences between functions and classes
        if self.obj_type == 'function':
            pass
        elif self.obj_type == 'class':
            funcs = get_functions(self.obj)

            for func in funcs:
                temp_parsed = Parsed(func[1])
                temp_parsed.parse()
                self.children[func[0]] = temp_parsed

        self.file_info = FileInfo(self.obj)

    def to_json(self):
        pass

    def to_yaml(self):
        pass

    def to_markdown(self):
        pass

    def to_rst(self):
        pass

    def __str__(self):
        return '<Parsed: {0}>'.format(self.obj.__name__)


class FileInfo:
    def __init__(self, obj: object):
        self.source, self.line_number = inspect.getsourcelines(obj)
        self.absolute_name = inspect.getfile(obj)
        self.relative_name = get_relative_path(obj)


class TestInfo:
    def __init__(self, info: dict):
        self._info = info
        self.requires_update = info.get('requires_update', True)
        self.time_stamp = info.get('time_stamp', '')
        self.test_id = info.get('test_id', -1)

        # TODO: Map other attributes


def parse_doc(docstring: str):
    """
    Parse the requirement and information from a docstring

    Args:
        docstring (str): the docstring of the test function

    Returns:
        dict: dictionary with info

        description: None if it could not be found,
        otherwise it is a string with the description inside of it

        test_info: A dictionary filled with information
        about the current test specification.

        requires_update: Bool representing whether this docstring needs
        to be updated
    """
    begin_marker = config['requirement_begin']
    end_marker = config['requirement_end']
    info_marker = config['requirement_info']

    if not docstring:
        return {'requires_update': False, 'description': None}

    trimmed = trim(docstring)
    if begin_marker not in trimmed or end_marker not in trimmed:
        return {'requires_update': False, 'description': None}

    doclist = trimmed.split('\n')

    requirement_begin = -1
    requirement_end = -1
    requirement_info = -1
    info_count = 0
    has_info = info_marker in trimmed

    for index, line in enumerate(doclist):
        if requirement_begin == -1 and begin_marker in line:
            requirement_begin = index
        if requirement_end == -1 and end_marker in line:
            requirement_end = index
        if has_info and info_marker in line:
            if info_count == 0:
                requirement_info = index
            info_count += 1
        elif not has_info and requirement_begin != -1 and requirement_end != -1:
            break

    if requirement_begin == -1 or requirement_end == -1:
        return {'requires_update': False, 'description': None}

    requirement_description = '\n'.join(doclist[requirement_begin + 1:requirement_end])

    if info_count > 1:
        raise MultipleStringError("Multiple {0} found in search_list.".format(info_marker))

    if requirement_info == -1:
        return {'requires_update': True, 'description': requirement_description}

    info_dict = info_line_status(doclist, requirement_info)
    info_dict['description'] = requirement_description

    return info_dict
