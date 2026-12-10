inductive UrlState where
  | noUrl | hasUrl

def UrlState.Field : UrlState → Type
  | .noUrl => Unit
  | .hasUrl => String

structure Request where
  url : String
  method : Option String

structure RequestBuilder (s : UrlState) where
  private mk ::
  private target : s.Field
  private verb : Option String

def RequestBuilder.new : RequestBuilder .noUrl := ⟨(), none⟩

def RequestBuilder.url (b : RequestBuilder s) (url : String) : RequestBuilder .hasUrl :=
  ⟨url, b.verb⟩

def RequestBuilder.method (b : RequestBuilder s) (method : String) : RequestBuilder s :=
  ⟨b.target, some method⟩

def RequestBuilder.build (b : RequestBuilder .hasUrl) : Request :=
  ⟨b.target, b.verb⟩
