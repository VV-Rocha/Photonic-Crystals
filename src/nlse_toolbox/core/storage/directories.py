import os

class StorageConfig:
    """ Class to handle storage configuration."""
    def __init__(
        self,
        storage_config: dict,
        *args,
        **kwargs,
        ):
        """ Initialize storage configuration.

        Args:
            storage_config (dict): Dictionary containing storage configuration parameters. With the following keys:
                - home (str): Base directory for storage.
                - store (str, optional): Storage mode, either "last" or "stride". Defaults to "last".
                - stride (int, optional): Stride value for "stride" storage mode. Required if store is "stride".
        """
        self.home = storage_config["home"]
        
        if "store" in storage_config.keys():
            self.store = storage_config["store"]
        else:
            self.store = "last"
        
        if "stride" in storage_config.keys():
            self.stride = storage_config["stride"]
        elif self.store == "last":
            self.stride = None
        else:
            self.stride = 1
        
        self.endswith_dash()
        
        self.config = self.home + "configs/"
        
        super().__init__(
            *args,
            **kwargs,
            )
        
    def endswith_dash(self,):
        """ Ensure the home directory ends with a slash."""
        if not self.home.endswith("/"):
            self.home += "/"
        
class FolderMethods(StorageConfig):
    def home_folder(self,):
        """ Ensure the home folder exists."""
        if not os.path.exists(self.home):
            os.makedirs(self.home)
    
    def config_folder(self,):
        if not os.path.exists(self.config):
            os.makedirs(self.config)
    
    def make_folder(self, relative_directory,):
        """ Create a folder at the specified relative directory if it does not exist."""
        self.home_folder()
        if not os.path.exists(self.home + relative_directory):
            os.makedirs(self.home + relative_directory)
            
    def get_directory(
        self,
        relative_directory = "",
        storage_mode = False,
    ):
        """ Get the full directory path for a given relative directory, creating it if necessary."""
        if "." in relative_directory:
            return self.home + relative_directory
        if storage_mode:
            self.make_folder(relative_directory = relative_directory)
        return self.home + relative_directory

class MetadataDirectories(FolderMethods):
    @property
    def metadata_rel_directory(self,):
        return "Metadata/"
    
    def metadata_filename(
        self,
        index,
    ):
        return f"metadata_{index}.h5"
    
    def get_metadata_dir(
        self,
        idx,
        storage_mode = False,
    ):
        return self.get_directory(self.metadata_rel_directory, storage_mode=storage_mode) + self.metadata_filename(index=idx)


class FieldDirectories(FolderMethods):
    @property
    def field_rel_directory(self,):
        return "Field/"
        
    def automatic_stride(self,):
        """ Automatically manage stride count for field storage."""
        if hasattr(self, "stride_count"):
            self.stride_count += 1
        else:
            self.stride_count = 1
        
    def field_filename(self, index=None):
        """ Get the filename for the field based on the storage mode and index."""
        if index is None:
            if self.store.lower() == "last":
                dir_ = "field_last.h5"
            elif self.store.lower() == "stride":
                if (index == None) or (index == ""):
                    index = self.stride_count
                dir_ = "field_" + str(index) + ".h5"
        else:
            dir_ = "field_" + str(index) + ".h5"
        return dir_
    
    def get_field_directory(
        self,
        index=None,
        storage_mode=False,
    ):
        """ Get the full directory path for the field based on the storage mode and index."""
        self.automatic_stride()
        return self.get_directory(self.field_rel_directory, storage_mode=storage_mode) + self.field_filename(index)